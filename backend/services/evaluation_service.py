from sqlalchemy.orm import Session

from schemas.api_schema import EvaluationActors

def create_evaluation_actors(db: Session, payload: EvaluationActors) -> list[dict]:
	from services.auth_service import create_user, user_data

	return [{"user": user_data(create_user(db, actor))} for actor in payload.users]
