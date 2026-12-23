from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import models
from config.db_connect import Base, engine
from routers.auth import auth_router
from routers.customers import customers_router
from routers.deliveries import deliveries_router
from routers.evaluation import evaluation_router
from routers.health import health_router
from routers.orders import orders_router
from routers.payments import payments_router
from routers.restaurants import restaurants_router
from routers.riders import riders_router
from routers.support import support_router

from utils.reponse_handler import response_handler


@asynccontextmanager
async def lifespan(_app: FastAPI):
  Base.metadata.create_all(bind=engine)
  yield


app = FastAPI(title="tomato: food delivery", lifespan=lifespan)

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

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(customers_router)
app.include_router(restaurants_router)
app.include_router(orders_router)
app.include_router(riders_router)
app.include_router(deliveries_router)
app.include_router(payments_router)
app.include_router(support_router)
app.include_router(evaluation_router)


@app.get("/")
def read_root():
  return response_handler(
    200,
    "welcome to tomato api...",
    None,
    True
  ).model_dump()
