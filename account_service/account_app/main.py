"""Account Service - FastAPI Application Entry Point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from account_app.api import account_routes, internal_routes
from account_app.redis_client import close_account_redis
from shared.app.database import close_db, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    await init_db()
    yield
    await close_account_redis()
    await close_db()


app = FastAPI(
    title="IdentityCore Account Service",
    description="User Account Management Service",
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

app.include_router(account_routes.router)
app.include_router(internal_routes.router)


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "account-service"}


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint."""
    return {
        "service": "IdentityCore Account Service",
        "version": "2.0.0",
        "docs": "/docs",
    }
