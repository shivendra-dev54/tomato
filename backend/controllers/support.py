from services import support_service
from controllers.utils.success import _success

def support(question: str):
	return _success(support_service.support_answer(question))