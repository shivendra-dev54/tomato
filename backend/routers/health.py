from fastapi import APIRouter
from controllers.health import health_controller

health_router = APIRouter(
  prefix="/server",
  tags=["Server Health"]
)

@health_router.get("/health", response_model=dict)
async def health_check():
  return await health_controller()