"""FastAPI application entry point for BriefReady."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.briefs import router as briefs_router
from app.api.requests import router as requests_router
from app.api.router import api_router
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
        description="Backend API for BriefReady – AI-Powered Project Requirement Clarification System.",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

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
    application.include_router(
        requests_router, prefix="/api/requests", tags=["Requests"]
    )
    application.include_router(
        briefs_router, prefix="/api/briefs", tags=["Briefs"]
    )

    @application.get("/", tags=["Root"])
    def read_root() -> dict[str, str]:
        """Return basic service metadata."""
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "health": f"{settings.api_v1_prefix}/health",
        }

    return application


app = create_application()
