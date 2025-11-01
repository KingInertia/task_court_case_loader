from fastapi import APIRouter
from src.services import get_resource_by_id, add_cases_by_res_id
from fastapi import BackgroundTasks
import asyncio

router = APIRouter(prefix="/cases", tags=["cases"])

@router.get("/newest_resources_id/{id}")
async def get_newest_resources_id(id:str):
    return await get_resource_by_id(id)    

@router.post("/add_cases_bulk/")
async def add_cases_bulk(res_ids: list[str], batch_size: int = 10, max_cvs_rows: int = 20):
    tasks = []
    for rid in res_ids:
        tasks.append(asyncio.create_task(add_cases_by_res_id(rid, batch_size, max_cvs_rows)))
    
    asyncio.create_task(asyncio.gather(*tasks))
    return {"status": "started", "message": "Adding to DB started in background"}
