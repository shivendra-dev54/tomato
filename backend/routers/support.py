from fastapi import APIRouter

from controllers import evaluation
from schemas.api_schema import SupportQuestion

support_router = APIRouter(prefix="/api/support", tags=["Customer Support"])


@support_router.post("/ask")
def ask(payload: SupportQuestion):
	return evaluation.support(payload.question)
