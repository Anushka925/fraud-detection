from fastapi import APIRouter, HTTPException
from app.services.seeder_service import seeder_service

router = APIRouter()

@router.post("/init")
async def init_schema():
    if seeder_service.progress["status"] == "busy":
        raise HTTPException(status_code=400, detail="Database is currently busy")
    return seeder_service.initialize_schema()
