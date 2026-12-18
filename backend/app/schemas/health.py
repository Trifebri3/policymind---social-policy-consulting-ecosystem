"""Pydantic schemas for health-check and database status responses."""

from typing import Literal

from pydantic import BaseModel


class DatabaseStatus(BaseModel):
    """Health status of a database backend."""

    name: str
    status: Literal["connected", "disconnected"]
    detail: str


class HealthResponse(BaseModel):
    """Liveness health-check response matching Sprint 1 contract."""

    status: Literal["healthy"]
    application: str
    version: str


class ReadinessResponse(BaseModel):
    """Readiness health-check response including database connectivity."""

    status: Literal["ready", "degraded"]
    application: str
    version: str
    environment: str
    timestamp: str
    databases: list[DatabaseStatus]
