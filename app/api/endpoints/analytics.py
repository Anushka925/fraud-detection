from fastapi import APIRouter, HTTPException
from app.services.fraud_service import fraud_service

router = APIRouter()

@router.get("/summary")
async def get_basic_analytics():
    """Returns the 8 basic analytics queries defined in Phase 2."""
    try:
        return fraud_service.get_basic_analytics()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/intermediate")
async def get_intermediate_analytics():
    """Returns the intermediate analytics queries defined in Phase 3."""
    try:
        return fraud_service.get_intermediate_analytics()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status")
async def get_status():
    """Returns the current progress/status of the fraud analytics service."""
    return fraud_service.progress
