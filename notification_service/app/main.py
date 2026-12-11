"""Notification Service - FastAPI Application Entry Point."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from notification_service.app.routes import router as notification_router

app = FastAPI(
    title="IdentityCore Notification Service",
    description="Email notification service (Anti-Corruption Layer over Yandex SMTP)",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
        "version": "1.0.0",
        "docs": "/docs",
    }