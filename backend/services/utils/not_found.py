from fastapi import HTTPException
from typing import NoReturn

def not_found(entity: str) -> NoReturn:
	raise HTTPException(status_code=404, detail=f"{entity} not found")