"""Routes package for CDP application."""

from src.routes.api import (
    segments_router,
    destinations_router,
    sync_router,
)

__all__ = [
    "segments_router",
    "destinations_router",
    "sync_router",
]
