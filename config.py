import os
import logging

# Configuración de timeouts y reintentos
REQUEST_TIMEOUT = 30  # Timeout en segundos para requests a Dialogflow CX
MAX_RETRIES = 3      # Número máximo de reintentos
RETRY_DELAY = 2      # Delay entre reintentos en segundos

# Configuración de logging
LOG_LEVEL = "INFO"   # Nivel de logging: DEBUG, INFO, WARNING, ERROR
LOG_TO_FILE = True   # Guardar logs en archivo
LOG_TO_CONSOLE = True # Mostrar logs en consola

# Configuración de la aplicación
DEBUG_MODE = True    # Modo debug para logging extra detallado

DEMO_USER_DATA = {
    "user_id": "user_12345",
    "name": "María García",
    "email": "maria.garcia@example.com",
    "membership_level": "premium",
    "preferred_language": "es",
    "location": "Medellín",
    "account_created": "2023-06-15",
    "last_purchase_date": "2024-10-10",
    "total_purchases": 15,
    "loyalty_points": 450
}

# You can also use different user profiles for testing
DEMO_USER_PROFILES = {
    "basic_user": {
        "user_id": "user_67890",
        "name": "John Doe",
        "email": "john.doe@example.com",
        "membership_level": "basic",
        "preferred_language": "en",
        "location": "New York",
        "account_created": "2024-01-10",
        "last_purchase_date": None,
        "total_purchases": 0,
        "loyalty_points": 0
    },
    "premium_user": {
        "user_id": "user_12345",
        "name": "María García",
        "email": "maria.garcia@example.com",
        "membership_level": "premium",
        "preferred_language": "es",
        "location": "Medellín",
        "account_created": "2023-06-15",
        "last_purchase_date": "2024-10-10",
        "total_purchases": 15,
        "loyalty_points": 450
    },
    "vip_user": {
        "user_id": "user_54321",
        "name": "Sophie Chen",
        "email": "sophie.chen@example.com",
        "membership_level": "vip",
        "preferred_language": "en",
        "location": "Singapore",
        "account_created": "2022-03-20",
        "last_purchase_date": "2024-10-16",
        "total_purchases": 87,
        "loyalty_points": 2340
    }
}

# Default user profile to use
ACTIVE_USER_PROFILE = "premium_user"

def get_user_data():
    """
    Get the current user data.
    In production, this would fetch from Redux store.
    """
    return DEMO_USER_PROFILES.get(ACTIVE_USER_PROFILE, DEMO_USER_DATA)