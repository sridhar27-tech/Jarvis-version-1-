# Deploying JARVIS v2.0 on Azure Container Apps

## Prerequisites
- Azure CLI (`az`)
- Azure Container Registry (ACR)

## Steps
1. Build and push the backend image to ACR:
   ```bash
   az acr build --registry <your-acr> --image jarvis-backend:2.0.0 ./backend
   ```
2. Create an Azure Container App environment and deploy:
   ```bash
   az containerapp up \
     --name jarvis-backend \
     --resource-group jarvis-rg \
     --image <your-acr>.azurecr.io/jarvis-backend:2.0.0 \
     --target-port 8000 \
     --ingress external
   ```
3. Configure `REDIS_URL` and API keys in Container App Secrets.
