from pydantic import BaseModel
from typing import TypeVar, Generic, Optional

T = TypeVar('T')

class ApiResponse(BaseModel, Generic[T]):
  """
  A generic reponse model for standardizing the API outputs.
  """
  status: int = 200
  message: str = "default response..."
  data: Optional[T] = None
  success: bool = True