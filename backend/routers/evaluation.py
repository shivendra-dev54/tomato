from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from config.db_connect import get_db
from config.dependencies import require_role
from controllers import api_controller
from models.user import User
from schemas.api_schema import EvaluationActors

evaluation_router = APIRouter(prefix="/api/eval", tags=["Evaluation"])
admin_user = require_role("ADMIN")


@evaluation_router.post("/actors")
def create_actors(
    payload: EvaluationActors,
    user: User = Depends(admin_user),
    db: Session = Depends(get_db),
):
    return api_controller.evaluation_actors(db, payload)
