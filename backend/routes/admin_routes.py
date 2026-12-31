from fastapi import APIRouter
router = APIRouter(prefix='/admin')
@router.get('/stats')
async def get_stats():
    return {}
