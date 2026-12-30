import os
from contextlib import asynccontextmanager
from fastapi.middleware.gzip import GZipMiddleware


from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from pymongo.errors import PyMongoError

from .api import sessions, telemetry
from .api.deps import get_db
from .config import get_settings  # importing this also loads .env
from .db_async import create_async_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = create_async_client()  # one client for the whole app
    app.state.db = client[get_settings().mongodb_db]
    yield
    await client.close()


app = FastAPI(title="F1 Telemetry API", version="0.1.0", lifespan=lifespan)

# Lets the React dev server (Vite, port 5173) call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["GET"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

@app.exception_handler(PyMongoError)
async def database_error(request: Request, exc: PyMongoError):
    # Do not leak connection details to the client
    return JSONResponse(status_code=503, content={"detail": "Database unavailable"})


@app.get("/api/health", tags=["health"])
async def health(db=Depends(get_db)):
    await db.command("ping")
    return {"status": "ok"}

@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse("/docs")


app.include_router(sessions.router)
app.include_router(telemetry.router)