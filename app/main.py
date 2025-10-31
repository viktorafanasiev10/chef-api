"""FastAPI application entrypoint."""

from fastapi import FastAPI

from app.db.mongodb import close_mongodb_connection, connect_to_mongodb
from app.routes import api_router

app = FastAPI(title="Chef API", version="0.1.0")
app.include_router(api_router)


@app.on_event("startup")
async def startup() -> None:
    await connect_to_mongodb(app)


@app.on_event("shutdown")
async def shutdown() -> None:
    await close_mongodb_connection(app)

