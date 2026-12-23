from utils.reponse_handler import response_handler

def _success(data, message: str = "Success") -> dict:
	return response_handler(200, message, data, True).model_dump(mode="json")