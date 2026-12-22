from utils.reponse_handler import response_handler

async def health_controller():
  """
  Endpoint for server health check.
  """
  return response_handler(
    200,
    "server running...",
    None,
    True
  ).model_dump()