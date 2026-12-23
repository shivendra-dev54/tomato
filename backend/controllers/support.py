from services import workflow_service
from controllers.utils.success import _success

def support(question: str):
	return _success(workflow_service.support_answer(question))