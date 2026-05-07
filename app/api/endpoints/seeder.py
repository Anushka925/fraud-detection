from fastapi import APIRouter, HTTPException, BackgroundTasks
from app.services.seeder_service import seeder_service

router = APIRouter()

@router.post("/run")
async def run_seeder(background_tasks: BackgroundTasks, scale: float = 0.1):
    if seeder_service.progress["status"] == "busy":
        raise HTTPException(status_code=400, detail="Seeder is already running")
    
    seeder_service.progress["status"] = "busy"
    background_tasks.add_task(seeder_service.seed_data, scale)
    return {"status": "started", "message": "Seeding started in the background"}

@router.get("/status")
async def get_status():
    return seeder_service.progress
