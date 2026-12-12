"""Notification Service - FastAPI Application Entry Point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from notification_app.routes import router as notification_router

app = FastAPI(
    title="IdentityCore Notification Service",
    description="Email notification service (Anti-Corruption Layer over Yandex SMTP)",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type", "X-Internal-Token"],
)

app.include_router(notification_router)


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "notification-service"}


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint."""
    return {
        "service": "IdentityCore Notification Service",
        "version": "2.0.0",
        "docs": "/docs",
    }
