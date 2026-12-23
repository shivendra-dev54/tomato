from fastapi import APIRouter

from controllers import api_controller
from schemas.api_schema import SupportQuestion

support_router = APIRouter(prefix="/api/support", tags=["Customer Support"])


@support_router.post("/ask")
def ask(payload: SupportQuestion):
    return api_controller.support(payload.question)
