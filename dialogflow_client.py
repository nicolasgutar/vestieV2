import os
import uuid
import logging
import time
import signal
from typing import Dict, Any
from dotenv import load_dotenv
from google.cloud.dialogflowcx_v3 import SessionsClient, AgentsClient
from google.cloud.dialogflowcx_v3.types import session
from google.api_core import exceptions as gcp_exceptions
import config

# Configure logging
log_handlers = []
if config.LOG_TO_CONSOLE:
    log_handlers.append(logging.StreamHandler())
if config.LOG_TO_FILE:
    log_handlers.append(logging.FileHandler('dialogflow_chat.log'))

logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=log_handlers
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

class TimeoutError(Exception):
    """Custom timeout exception."""
    pass

def timeout_handler(signum, frame):
    """Handler para timeout de requests."""
    raise TimeoutError("Request timeout - la operación tomó demasiado tiempo")

class DialogflowCXChatbot:
    def __init__(self):
        """
        Initialize the Dialogflow CX chatbot with environment variables.
        Simplified version without session parameters - uses prompt template instead.
        """
        logger.info("Inicializando DialogflowCXChatbot (Prompt Template Mode)...")

        self.project_id = os.getenv('PROJECT_ID')
        self.location_id = os.getenv('LOCATION_ID')
        self.agent_id = os.getenv('AGENT_ID')
        self.language_code = os.getenv('LANGUAGE_CODE', 'en-us')

        logger.info(f"Variables de entorno cargadas:")
        logger.info(f"  PROJECT_ID: {self.project_id}")
        logger.info(f"  LOCATION_ID: {self.location_id}")
        logger.info(f"  AGENT_ID: {self.agent_id}")
        logger.info(f"  LANGUAGE_CODE: {self.language_code}")
        logger.info(f"  REQUEST_TIMEOUT: {config.REQUEST_TIMEOUT}s")
        logger.info(f"  MAX_RETRIES: {config.MAX_RETRIES}")

        # Validate required environment variables
        if not all([self.project_id, self.location_id, self.agent_id]):
            error_msg = "Missing required environment variables: PROJECT_ID, LOCATION_ID, AGENT_ID"
            logger.error(error_msg)
            raise ValueError(error_msg)

        # Build agent path
        self.agent = f"projects/{self.project_id}/locations/{self.location_id}/agents/{self.agent_id}"
        logger.info(f"Agent path construido: {self.agent}")

        # Initialize session client
        logger.info("Inicializando session client...")
        self._init_session_client()

        # Generate a session ID for this chatbot instance
        self.session_id = str(uuid.uuid4())
        self.session_path = f"{self.agent}/sessions/{self.session_id}"
        logger.info(f"Session path creado: {self.session_path}")
        logger.info("DialogflowCXChatbot inicializado correctamente (Prompt Template Mode)")

    def _init_session_client(self):
        """Initialize the Dialogflow CX session client with proper regional endpoint."""
        try:
            client_options = None

            # Parse agent path to get location
            logger.info(f"Parseando agent path: {self.agent}")
            agent_components = AgentsClient.parse_agent_path(self.agent)
            location_id = agent_components["location"]
            logger.info(f"Location extraída: {location_id}")

            # Set regional endpoint if not global
            if location_id != "global":
                api_endpoint = f"{location_id}-dialogflow.googleapis.com:443"
                logger.info(f"Configurando endpoint regional: {api_endpoint}")
                client_options = {"api_endpoint": api_endpoint}
            else:
                logger.info("Usando endpoint global")

            logger.info("Creando SessionsClient...")
            start_time = time.time()
            self.session_client = SessionsClient(client_options=client_options)
            init_time = time.time() - start_time
            logger.info(f"SessionsClient creado correctamente en {init_time:.2f}s")

        except Exception as e:
            logger.error(f"Error inicializando session client: {str(e)}")
            logger.exception("Stacktrace completo:")
            raise

    def detect_intent_text(self, text: str) -> str:
        """
        Detects the intent of the text using Dialogflow CX with timeout and retry logic.
        Simplified version without session parameters.

        Args:
            text (str): The input text to process (can include user info template)

        Returns:
            str: The response text from the agent
        """
        start_time = time.time()
        logger.info(f"Procesando mensaje (longitud: {len(text)} chars)")
        logger.info(f"Session path: {self.session_path}")

        for attempt in range(config.MAX_RETRIES):
            try:
                if attempt > 0:
                    logger.info(f"Intento {attempt + 1}/{config.MAX_RETRIES}")
                    time.sleep(config.RETRY_DELAY)

                return self._make_request_with_timeout(text)

            except TimeoutError as e:
                logger.error(f"Timeout en intento {attempt + 1}: {str(e)}")
                if attempt == config.MAX_RETRIES - 1:
                    return "⏱️ Timeout: La respuesta está tomando demasiado tiempo. Intenta nuevamente."

            except gcp_exceptions.GoogleAPIError as e:
                logger.error(f"Error de API de Google en intento {attempt + 1}: {str(e)}")
                if attempt == config.MAX_RETRIES - 1:
                    return f"❌ Error de API: {str(e)}"

            except Exception as e:
                error_time = time.time() - start_time
                logger.error(f"Error inesperado en intento {attempt + 1} después de {error_time:.2f}s: {str(e)}")
                logger.exception("Stacktrace completo del error:")
                if attempt == config.MAX_RETRIES - 1:
                    return f"Error al procesar el mensaje: {str(e)}"

        return "Error: Se agotaron todos los intentos de conexión."

    def _make_request_with_timeout(self, text: str) -> str:
        """Make the actual request to Dialogflow CX with timeout handling."""

        # Configurar timeout alarm (solo en sistemas Unix-like)
        try:
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(config.REQUEST_TIMEOUT)
        except AttributeError:
            # Windows no soporta SIGALRM, usaremos solo logging de tiempo
            logger.warning("Sistema Windows detectado - timeout por signal no disponible")

        try:
            # Create text input
            logger.debug("Creando TextInput...")
            text_input = session.TextInput(text=text)

            logger.debug("Creando QueryInput...")
            query_input = session.QueryInput(text=text_input, language_code=self.language_code)

            # Create simple request WITHOUT session parameters
            logger.debug("Creando DetectIntentRequest (sin session parameters)...")
            request = session.DetectIntentRequest(
                session=self.session_path,
                query_input=query_input
                # NO query_params - using prompt template instead
            )

            logger.info("Enviando request a Dialogflow CX...")
            request_start = time.time()

            # Get response
            response = self.session_client.detect_intent(request=request)

            request_time = time.time() - request_start
            logger.info(f"Respuesta recibida de Dialogflow CX en {request_time:.2f}s")

            # Cancelar timeout alarm
            try:
                signal.alarm(0)
            except AttributeError:
                pass

            # Log response details
            if config.DEBUG_MODE:
                logger.debug(f"Query result text: {response.query_result.text}")
                logger.debug(f"Intent: {response.query_result.intent.display_name if response.query_result.intent else 'None'}")
                logger.debug(f"Confidence: {response.query_result.intent_detection_confidence}")

            # Extract response messages
            response_messages = [
                " ".join(msg.text.text) for msg in response.query_result.response_messages
            ]

            final_response = " ".join(response_messages) if response_messages else "Lo siento, no pude procesar tu mensaje."

            logger.info(f"Respuesta procesada: '{final_response[:100]}{'...' if len(final_response) > 100 else ''}'")
            return final_response

        except TimeoutError:
            # Cancelar timeout alarm
            try:
                signal.alarm(0)
            except AttributeError:
                pass
            raise

        except Exception as e:
            # Cancelar timeout alarm
            try:
                signal.alarm(0)
            except AttributeError:
                pass
            raise

    def reset_session(self):
        """Reset the session by generating a new session ID."""
        old_session_id = self.session_id
        self.session_id = str(uuid.uuid4())
        self.session_path = f"{self.agent}/sessions/{self.session_id}"
        logger.info(f"Sesión reiniciada: {old_session_id} -> {self.session_id}")

    def get_session_info(self) -> dict:
        """Get current session information."""
        info = {
            "project_id": self.project_id,
            "location_id": self.location_id,
            "agent_id": self.agent_id,
            "session_id": self.session_id,
            "language_code": self.language_code,
            "timeout": config.REQUEST_TIMEOUT,
            "max_retries": config.MAX_RETRIES,
            "mode": "prompt_template"
        }
        logger.debug(f"Información de sesión solicitada: {info}")
        return info

