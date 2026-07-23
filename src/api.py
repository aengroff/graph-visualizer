"""FastAPI application for the graph visualizer.

This module maintains backward compatibility by re-exporting the app
from the new modular structure.
"""

from src.api.app import app

__all__ = ["app"]
