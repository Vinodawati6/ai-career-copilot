from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import (
    applications,
    auth,
    builder,
    chat,
    dashboard,
    interviews,
    jobs,
    profile,
    resumes,
    skills,
)
from app.core.config import get_settings
from app.core.rate_limiter import rate_limiter
from app.database.init_db import init_db

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI Career Copilot — Personal AI-Powered Career Intelligence Platform",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_origin_regex=r"^https://[a-zA-Z0-9-]+\.(onrender\.com|vercel\.app|netlify\.app)$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def global_rate_limit_middleware(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        client_ip = request.client.host if request.client else "unknown"
        try:
            rate_limiter.check(f"global:{client_ip}", limit=settings.RATE_LIMIT_REQUESTS_PER_MINUTE, window_seconds=60)
        except Exception as exc:
            if hasattr(exc, "status_code") and exc.status_code == 429:
                return JSONResponse(status_code=429, content={"detail": exc.detail})
    return await call_next(request)


prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(profile.router, prefix=prefix)
app.include_router(resumes.router, prefix=prefix)
app.include_router(jobs.router, prefix=prefix)
app.include_router(chat.router, prefix=prefix)
app.include_router(skills.router, prefix=prefix)
app.include_router(interviews.router, prefix=prefix)
app.include_router(builder.router, prefix=prefix)
app.include_router(applications.router, prefix=prefix)
app.include_router(dashboard.router, prefix=prefix)


@app.api_route("/", methods=["GET", "HEAD"])
def root_status():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "health": "/health",
        "docs": "/docs",
    }


@app.api_route("/health", methods=["GET", "HEAD"])
def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
    }
