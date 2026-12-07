"""
Model Management API Routes
Handles model selection, listing, and switching
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging

from core.model_registry import registry, ModelProvider, ModelCapability, ModelInfo
from core.model_loader import loader
from api.middleware import get_optional_user
from database.models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/models", tags=["models"])


# Pydantic Schemas
class ModelInfoResponse(BaseModel):
    """Model information response"""
    id: str
    name: str
    provider: str
    capabilities: List[str]
    context_window: int
    max_tokens: int
    cost_per_1k_tokens: float
    requires_api_key: bool
    is_available: bool
    description: str


class ModelListResponse(BaseModel):
    """List of available models"""
    models: List[ModelInfoResponse]
    total: int
    default_model: str


class ModelSwitchRequest(BaseModel):
    """Request to switch active model"""
    model_id: str = Field(..., description="ID of the model to switch to")


class ModelSwitchResponse(BaseModel):
    """Response after switching model"""
    success: bool
    model_id: str
    model_name: str
    provider: str
    message: str
    timestamp: str


class ModelTestRequest(BaseModel):
    """Request to test a model"""
    model_id: str
    test_prompt: str = "Hello, how are you?"


class ModelTestResponse(BaseModel):
    """Response from model test"""
    success: bool
    model_id: str
    response: str
    latency_ms: float
    error: Optional[str] = None


# API Endpoints

@router.get("/", response_model=ModelListResponse)
async def list_models(
    provider: Optional[str] = None,
    capability: Optional[str] = None,
    available_only: bool = True,
    current_user: Optional[User] = Depends(get_optional_user)
):
    """
    List all available AI models
    
    Query Parameters:
    - provider: Filter by provider (ollama, openai, anthropic)
    - capability: Filter by capability (chat, code, vision, function_calling)
    - available_only: Only show models that are currently available (default: true)
    
    Returns list of models with their details
    """
    try:
        # Parse filters
        provider_enum = None
        if provider:
            try:
                provider_enum = ModelProvider(provider.lower())
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid provider: {provider}. Valid options: ollama, openai, anthropic"
                )
        
        capability_enum = None
        if capability:
            try:
                capability_enum = ModelCapability(capability.lower())
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid capability: {capability}. Valid options: chat, code, vision, function_calling"
                )
        
        # Get models from registry
        models = registry.list_models(
            provider=provider_enum,
            capability=capability_enum
        )
        
        # Filter by availability if requested
        if available_only:
            models = [m for m in models if registry.is_model_available(m.id)]
        
        # Convert to response format
        model_responses = [
            ModelInfoResponse(
                id=model.id,
                name=model.name,
                provider=model.provider.value,
                capabilities=[cap.value for cap in model.capabilities],
                context_window=model.context_window,
                max_tokens=model.max_tokens,
                cost_per_1k_tokens=model.cost_per_1k_tokens,
                requires_api_key=model.requires_api_key,
                is_available=registry.is_model_available(model.id),
                description=model.description
            )
            for model in models
        ]
        
        default_model = registry.get_default_model()
        
        logger.info(f"Listed {len(model_responses)} models")
        
        return ModelListResponse(
            models=model_responses,
            total=len(model_responses),
            default_model=default_model
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing models: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list models: {str(e)}")


@router.get("/{model_id}", response_model=ModelInfoResponse)
async def get_model(
    model_id: str,
    current_user: Optional[User] = Depends(get_optional_user)
):
    """
    Get detailed information about a specific model
    
    Path Parameters:
    - model_id: ID of the model to retrieve
    
    Returns detailed model information
    """
    try:
        model = registry.get(model_id)
        
        if not model:
            raise HTTPException(
                status_code=404,
                detail=f"Model not found: {model_id}"
            )
        
        return ModelInfoResponse(
            id=model.id,
            name=model.name,
            provider=model.provider.value,
            capabilities=[cap.value for cap in model.capabilities],
            context_window=model.context_window,
            max_tokens=model.max_tokens,
            cost_per_1k_tokens=model.cost_per_1k_tokens,
            requires_api_key=model.requires_api_key,
            is_available=registry.is_model_available(model.id),
            description=model.description
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting model {model_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get model: {str(e)}")


@router.post("/switch", response_model=ModelSwitchResponse)
async def switch_model(
    request: ModelSwitchRequest,
    current_user: Optional[User] = Depends(get_optional_user)
):
    """
    Switch the active AI model
    
    Request Body:
    - model_id: ID of the model to switch to
    
    Returns confirmation of the model switch
    """
    try:
        model_id = request.model_id
        
        # Validate model exists
        model = registry.get(model_id)
        if not model:
            raise HTTPException(
                status_code=404,
                detail=f"Model not found: {model_id}"
            )
        
        # Check if model is available
        if not registry.is_model_available(model_id):
            if model.requires_api_key:
                provider_name = model.provider.value.upper()
                raise HTTPException(
                    status_code=400,
                    detail=f"Model requires {provider_name}_API_KEY environment variable to be set"
                )
            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Model is not currently available: {model_id}"
                )
        
        # Load the model
        loader.load_model(model_id)
        
        # Update brain to use new model (if using old brain system)
        try:
            from core.brain import brain
            brain.model = model_id
            logger.info(f"Updated brain model to: {model_id}")
        except Exception as e:
            logger.warning(f"Could not update brain model: {e}")
        
        logger.info(f"Successfully switched to model: {model.name} ({model.provider.value})")
        
        return ModelSwitchResponse(
            success=True,
            model_id=model.id,
            model_name=model.name,
            provider=model.provider.value,
            message=f"Successfully switched to {model.name}",
            timestamp=datetime.now().isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error switching model: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to switch model: {str(e)}")


@router.post("/test", response_model=ModelTestResponse)
async def test_model(
    request: ModelTestRequest,
    current_user: Optional[User] = Depends(get_optional_user)
):
    """
    Test a model by sending a sample prompt
    
    Request Body:
    - model_id: ID of the model to test
    - test_prompt: Optional test prompt (default: "Hello, how are you?")
    
    Returns the model's response and performance metrics
    """
    try:
        import time
        
        model_id = request.model_id
        test_prompt = request.test_prompt
        
        # Validate model exists and is available
        model = registry.get(model_id)
        if not model:
            raise HTTPException(
                status_code=404,
                detail=f"Model not found: {model_id}"
            )
        
        if not registry.is_model_available(model_id):
            return ModelTestResponse(
                success=False,
                model_id=model_id,
                response="",
                latency_ms=0,
                error=f"Model not available. {'API key required.' if model.requires_api_key else 'Model not accessible.'}"
            )
        
        # Load and test the model
        loader.load_model(model_id)
        
        # Measure latency
        start_time = time.time()
        
        try:
            response = loader.generate(
                model_id=model_id,
                messages=[{"role": "user", "content": test_prompt}],
                temperature=0.7,
                max_tokens=100
            )
            
            latency_ms = (time.time() - start_time) * 1000
            
            logger.info(f"Model {model_id} test successful. Latency: {latency_ms:.2f}ms")
            
            return ModelTestResponse(
                success=True,
                model_id=model_id,
                response=response,
                latency_ms=round(latency_ms, 2),
                error=None
            )
            
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            error_msg = str(e)
            
            logger.error(f"Model {model_id} test failed: {error_msg}")
            
            return ModelTestResponse(
                success=False,
                model_id=model_id,
                response="",
                latency_ms=round(latency_ms, 2),
                error=error_msg
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error testing model: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to test model: {str(e)}")


@router.get("/providers/list", response_model=Dict[str, List[str]])
async def list_providers():
    """
    Get list of available providers and their models
    
    Returns dictionary mapping provider names to lists of model IDs
    """
    try:
        providers = {}
        
        for provider in ModelProvider:
            models = registry.list_models(provider=provider)
            providers[provider.value] = [m.id for m in models]
        
        return providers
        
    except Exception as e:
        logger.error(f"Error listing providers: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list providers: {str(e)}")


@router.get("/capabilities/list", response_model=Dict[str, List[str]])
async def list_capabilities():
    """
    Get list of capabilities and models that support them
    
    Returns dictionary mapping capability names to lists of model IDs
    """
    try:
        capabilities = {}
        
        for capability in ModelCapability:
            models = registry.list_models(capability=capability)
            capabilities[capability.value] = [m.id for m in models]
        
        return capabilities
        
    except Exception as e:
        logger.error(f"Error listing capabilities: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list capabilities: {str(e)}")
