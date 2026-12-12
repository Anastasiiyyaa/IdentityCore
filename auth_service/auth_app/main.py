"""Auth Service - FastAPI Application Entry Point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from auth_app.api import auth_routes
from shared.app.redis_client import close_redis


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    yield
    await close_redis()


app = FastAPI(
    title="IdentityCore Auth Service",
    description="Authentication and Session Management Service",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Session-Token"],
)

app.include_router(auth_routes.router)
app.include_router(auth_routes.internal_router)


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "auth-service"}


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint."""
    return {
        "service": "IdentityCore Auth Service",
        "version": "2.0.0",
        "docs": "/docs",
    }
