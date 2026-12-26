from fastapi import APIRouter

from controllers import support
from schemas.api_schema import SupportQuestion

support_router = APIRouter(prefix="/api/support", tags=["Customer Support"])


@support_router.post("/ask")
def ask(payload: SupportQuestion):
	return support.support(payload.question)
