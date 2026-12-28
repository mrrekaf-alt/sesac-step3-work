from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.idols import router as idols_router
from app.core.config import PROFILES_DIR
from app.db.database import initialize_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="버추얼 아이돌 챗봇 API", lifespan=lifespan)
app.include_router(idols_router)
app.mount("/profiles", StaticFiles(directory=PROFILES_DIR), name="profiles")
