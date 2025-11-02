"""FastAPI application entrypoint."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import SETTINGS
from app.db.mongodb import close_mongodb_connection, connect_to_mongodb
from app.routes import api_router

app = FastAPI(title=SETTINGS.app_name, version=SETTINGS.app_version)

app.add_middleware(
    CORSMiddleware,
    allow_origins=SETTINGS.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(api_router)


@app.on_event("startup")
async def startup() -> None:
    await connect_to_mongodb(app)


@app.on_event("shutdown")
async def shutdown() -> None:
    await close_mongodb_connection(app)
