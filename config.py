# -*- coding: utf-8 -*-
"""
Configuration Management
Environment-specific settings
"""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class Config:
    """Base configuration"""
    
    # Flask
    SECRET_KEY: str = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-prod')
    DEBUG: bool = False
    TESTING: bool = False
    
    # LLM
    GOOGLE_API_KEY: str = os.getenv('GOOGLE_API_KEY', '')
    LLM_MODEL: str = 'gemini-2.0-flash'
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_RETRIES: int = 3
    
    # Weather
    WEATHER_SERVER_URL: str = os.getenv('WEATHER_SERVER_URL', 'http://localhost:8000/get_weather')
    AQI_SERVER_URL: str = os.getenv('AQI_SERVER_URL', 'http://localhost:8001/get_air_quality')
    
    # Email
    EMAIL_USER: str = os.getenv('EMAIL_USER', '')
    EMAIL_PASSWORD: str = os.getenv('EMAIL_PASSWORD', '')
    EMAIL_HOST: str = os.getenv('EMAIL_HOST', 'smtp.gmail.com')
    EMAIL_PORT: int = int(os.getenv('EMAIL_PORT', 587))
    
    # Session
    SESSION_EXPIRY_HOURS: int = 24
    
    # Logging
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')


@dataclass
class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG: bool = True
    LOG_LEVEL: str = 'DEBUG'


@dataclass
class ProductionConfig(Config):
    """Production configuration"""
    DEBUG: bool = False
    LOG_LEVEL: str = 'WARNING'


@dataclass
class TestingConfig(Config):
    """Testing configuration"""
    TESTING: bool = True
    DEBUG: bool = True
    LLM_MAX_RETRIES: int = 1  # Faster tests


def get_config(env: Optional[str] = None) -> Config:
    """
    Get configuration based on environment.
    
    Args:
        env: Environment name ('development', 'production', 'testing')
            If None, uses FLASK_ENV environment variable
    
    Returns:
        Configuration instance
    """
    if env is None:
        env = os.getenv('FLASK_ENV', 'development')
    
    configs = {
        'development': DevelopmentConfig(),
        'production': ProductionConfig(),
        'testing': TestingConfig()
    }
    
    return configs.get(env, DevelopmentConfig())