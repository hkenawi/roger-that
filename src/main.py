"""Expose Roger's ASGI application for Uvicorn and Cloud Run source builds.

Composition creates the HTTP object only; data loading and optional integrations
run inside the FastAPI lifespan, never during a recruiting-module import."""

from fastapi import FastAPI

from src.api import create_application

app: FastAPI = create_application()
