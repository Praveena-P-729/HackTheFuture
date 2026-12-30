"""FastAPI application entry point for Requirement Clarity."""

from collections import defaultdict, deque
from contextlib import asynccontextmanager
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.auth import router as auth_router
from app.api.briefs import router as briefs_router
from app.api.orchestration import router as orchestration_router
from app.api.requests import router as requests_router
from app.api.router import api_router
from app.api.test_cases import router as test_cases_router
from app.config import get_settings
from app.db import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure SQLite database schema exists at startup."""
    init_db()
    yield


def create_application() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Backend API for AI-Powered Project Requirement Clarification System.",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "Authorization", "X-User-Role", "X-Project-Scope"],
    )

    rate_buckets: dict[str, deque[float]] = defaultdict(deque)
    rate_limit_max = 120
    rate_limit_window = 60.0

    @application.middleware("http")
    async def rate_limit_api(request: Request, call_next):
        """Lightweight in-memory sliding-window rate limiter for /api/ routes."""
        if request.url.path.startswith("/api/"):
            client_ip = request.client.host if request.client else "unknown"
            now = time.monotonic()
            bucket = rate_buckets[client_ip]
            while bucket and now - bucket[0] > rate_limit_window:
                bucket.popleft()
            if len(bucket) >= rate_limit_max:
                return JSONResponse(
                    status_code=429,
                    content={
                        "success": False,
                        "message": "Too many requests. Please wait a moment and try again.",
                    },
                )
            bucket.append(now)
        return await call_next(request)

    @application.middleware("http")
    async def add_security_headers(request: Request, call_next):
        """Attach baseline security headers to all API responses."""
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin"
        )
        return response

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(
        _request: Request, _exc: Exception
    ) -> JSONResponse:
        """Return a safe error payload without exposing internal stack traces."""
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": "An unexpected server error occurred. Please try again later.",
            },
        )

    application.include_router(api_router, prefix=settings.api_v1_prefix)
    application.include_router(auth_router, prefix="/api/auth", tags=["Auth"])
    application.include_router(
        requests_router, prefix="/api/requests", tags=["Requests"]
    )
    application.include_router(
        briefs_router, prefix="/api/briefs", tags=["Briefs"]
    )
    application.include_router(
        test_cases_router, prefix="/api/briefs", tags=["Test Cases"]
    )
    application.include_router(
        orchestration_router, prefix="/api/workflow", tags=["Orchestration"]
    )

    @application.get("/", tags=["Root"])
    def read_root() -> dict[str, str]:
        """Basic root endpoint confirming the API service is running."""
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "status": "running",
        }

    return application


app = create_application()
