from utils.schemas import ApiResponse
from typing import Optional, TypeVar

T = TypeVar('T')

def response_handler(
    status: int,
    message: str,
    data: Optional[T],
    success: bool
):
  return ApiResponse(
    status=status,
    message=message,
    data=data,
    success=success
  )