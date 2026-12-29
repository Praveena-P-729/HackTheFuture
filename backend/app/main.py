"""FastAPI application entry point for BriefReady."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.config import get_settings


def create_application() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Backend API for BriefReady – AI-Powered Project Requirement Clarification System.",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router, prefix=settings.api_v1_prefix)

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
