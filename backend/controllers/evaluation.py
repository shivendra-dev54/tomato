from sqlalchemy.orm import Session

from schemas.api_schema import EvaluationActors
from services import evaluation_service
from controllers.utils.success import _success

def evaluation_actors(db: Session, payload: EvaluationActors):
	return _success(
		evaluation_service.create_evaluation_actors(db, payload),
		"Evaluation actors created",
	)
