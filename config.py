import os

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

# Configuración del servicio de user_conversations
# Cambia la URL si ejecutas el servicio en otro puerto/host. Ej: http://127.0.0.1:8000
USER_CONVERSATIONS_URL = os.getenv('USER_CONVERSATIONS_URL', 'http://127.0.0.1:8000')
USER_CONVERSATIONS_TIMEOUT = int(os.getenv('USER_CONVERSATIONS_TIMEOUT', '5'))  # segundos
NOTIFY_USER_CONVERSATIONS = True  # Habilita/deshabilita las notificaciones al servicio

DEMO_USER_DATA = {
    "user_id": "user_12345",
    "name": "María García",
    "email": "maria.garcia@example.com",
    "membership_level": "premium",
    "business_industry": "Technology",
    "location": "Medellín",
    "account_created": "2023-06-15"
}

# You can also use different user profiles for testing
DEMO_USER_PROFILES = {
    "basic_user": {
        "user_id": "user_67890",
        "name": "Laura",
        "email": "john.doe@example.com",
        "membership_level": "basic",
        "business_industry": "Retail",
        "location": "New York",
        "account_created": "2024-01-10"
    },
    "premium_user": {
        "user_id": "user_12345",
        "name": "Sean",
        "email": "maria.garcia@example.com",
        "membership_level": "premium",
        "business_industry": "Technology",
        "location": "Florida",
        "account_created": "2023-06-15"
    },
    "business_user": {
        "user_id": "user_54321",
        "name": "Joyce",
        "email": "sophie.chen@example.com",
        "membership_level": "premium",
        "business_industry": "Finance",
        "location": "Washington",
        "account_created": "2022-03-20"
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