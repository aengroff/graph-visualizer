"""Configuration management for the graph visualizer backend."""

import os
from typing import Optional


class Config:
    """Base configuration class."""
    
    # Database configuration
    DB_HOST: str = "localhost"
    DB_PORT: int = 6024
    DB_NAME: str = os.getenv("DB_NAME", "graph_visualizer")
    DB_USER: str = os.getenv("DB_USER", "graph_admin")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "G6#wuzz!tFl0p")
    
    @classmethod
    def get_database_url(cls) -> str:
        """Construct database connection URL."""
        return (
            f"postgresql://{cls.DB_USER}:{cls.DB_PASSWORD}"
            f"@{cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_NAME}"
        )


class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG: bool = True


class ProductionConfig(Config):
    """Production environment configuration."""
    DEBUG: bool = False


def get_config() -> Config:
    """Get configuration based on environment."""
    env = os.getenv("ENV", "development").lower()
    
    if env == "production":
        return ProductionConfig()
    return DevelopmentConfig()
