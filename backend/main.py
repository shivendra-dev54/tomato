from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# routers
from routers.health import health_router

# utils
from utils.reponse_handler import response_handler


# main app
app = FastAPI(title="tomato: food delivery")

# allowed origins
origins = [
  "*"
]

# cors middleware
app.add_middleware(
  CORSMiddleware,
  allow_origins=origins,
  allow_credentials=True,
  allow_methods="*",
  allow_headers="*"
)

# routers
app.include_router(health_router)

# default route
@app.get("/")
def read_root():
  return response_handler(
    200,
    "welcome to tomato api...",
    None,
    True
  ).model_dump()
