#!/usr/bin/env python3
"""
Script de diagnóstico para la aplicación de chat Dialogflow CX
Ayuda a identificar problemas de configuración, conexión y autenticación
"""

import os
import sys
import time
import logging
from dotenv import load_dotenv
from google.cloud.dialogflowcx_v3 import SessionsClient, AgentsClient
from google.auth import default
from google.auth.exceptions import DefaultCredentialsError

# Configure basic logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - DIAGNOSTIC - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_environment_variables():
    """Verificar variables de entorno."""
    logger.info("=== VERIFICANDO VARIABLES DE ENTORNO ===")

    load_dotenv()

    required_vars = ['PROJECT_ID', 'LOCATION_ID', 'AGENT_ID']
    optional_vars = ['LANGUAGE_CODE', 'GOOGLE_APPLICATION_CREDENTIALS']

    missing_vars = []

    for var in required_vars:
        value = os.getenv(var)
        if value:
            logger.info(f"✅ {var}: {value}")
        else:
            logger.error(f"❌ {var}: NO CONFIGURADA")
            missing_vars.append(var)

    for var in optional_vars:
        value = os.getenv(var)
        if value:
            logger.info(f"✅ {var}: {value}")
        else:
            logger.info(f"ℹ️  {var}: No configurada (opcional)")

    if missing_vars:
        logger.error(f"Variables faltantes: {', '.join(missing_vars)}")
        return False

    return True

def check_google_credentials():
    """Verificar credenciales de Google Cloud."""
    logger.info("=== VERIFICANDO CREDENCIALES DE GOOGLE CLOUD ===")

    try:
        credentials, project = default()
        logger.info(f"✅ Credenciales encontradas")
        logger.info(f"✅ Proyecto por defecto: {project}")

        # Verificar si las credenciales están válidas
        if hasattr(credentials, 'valid') and not credentials.valid:
            if hasattr(credentials, 'refresh'):
                logger.info("🔄 Refrescando credenciales...")
                credentials.refresh()
                logger.info("✅ Credenciales refrescadas")

        return True

    except DefaultCredentialsError as e:
        logger.error(f"❌ Error de credenciales: {str(e)}")
        logger.error("💡 Soluciones:")
        logger.error("   1. Ejecuta: gcloud auth application-default login")
        logger.error("   2. O configura GOOGLE_APPLICATION_CREDENTIALS")
        return False
    except Exception as e:
        logger.error(f"❌ Error inesperado con credenciales: {str(e)}")
        return False

def check_dialogflow_connection():
    """Verificar conexión con Dialogflow CX."""
    logger.info("=== VERIFICANDO CONEXIÓN CON DIALOGFLOW CX ===")

    try:
        project_id = os.getenv('PROJECT_ID')
        location_id = os.getenv('LOCATION_ID')
        agent_id = os.getenv('AGENT_ID')

        if not all([project_id, location_id, agent_id]):
            logger.error("❌ Variables de entorno faltantes")
            return False

        # Construir agent path
        agent_path = f"projects/{project_id}/locations/{location_id}/agents/{agent_id}"
        logger.info(f"🔗 Agent path: {agent_path}")

        # Configurar endpoint
        client_options = None
        if location_id != "global":
            api_endpoint = f"{location_id}-dialogflow.googleapis.com:443"
            logger.info(f"🌐 Endpoint: {api_endpoint}")
            client_options = {"api_endpoint": api_endpoint}

        # Crear cliente
        logger.info("🔄 Creando SessionsClient...")
        start_time = time.time()

        session_client = SessionsClient(client_options=client_options)

        init_time = time.time() - start_time
        logger.info(f"✅ SessionsClient creado en {init_time:.2f}s")

        # Verificar que el agente existe
        logger.info("🔄 Verificando existencia del agente...")
        try:
            agents_client = AgentsClient(client_options=client_options)
            agent = agents_client.get_agent(name=agent_path)
            logger.info(f"✅ Agente encontrado: {agent.display_name}")
            logger.info(f"✅ Estado del agente: {agent.start_flow}")
            return True

        except Exception as e:
            logger.error(f"❌ Error verificando agente: {str(e)}")
            logger.error("💡 Verifica que el AGENT_ID y LOCATION_ID sean correctos")
            return False

    except Exception as e:
        logger.error(f"❌ Error de conexión: {str(e)}")
        logger.exception("Stacktrace completo:")
        return False

def test_simple_request():
    """Probar una request simple a Dialogflow CX."""
    logger.info("=== PROBANDO REQUEST SIMPLE ===")

    try:
        from dialogflow_client import DialogflowCXChatbot

        logger.info("🔄 Inicializando chatbot...")
        chatbot = DialogflowCXChatbot()

        logger.info("🔄 Enviando mensaje de prueba...")
        start_time = time.time()

        response = chatbot.detect_intent_text("Hello")

        response_time = time.time() - start_time
        logger.info(f"✅ Respuesta recibida en {response_time:.2f}s")
        logger.info(f"✅ Respuesta: {response}")

        return True

    except Exception as e:
        logger.error(f"❌ Error en request de prueba: {str(e)}")
        logger.exception("Stacktrace completo:")
        return False

def check_dependencies():
    """Verificar dependencias instaladas."""
    logger.info("=== VERIFICANDO DEPENDENCIAS ===")

    dependencies = [
        'google.cloud.dialogflowcx_v3',
        'gradio',
        'dotenv'
    ]

    all_ok = True

    for dep in dependencies:
        try:
            __import__(dep)
            logger.info(f"✅ {dep}: Instalada")
        except ImportError:
            logger.error(f"❌ {dep}: NO INSTALADA")
            all_ok = False

    if not all_ok:
        logger.error("💡 Instala las dependencias: pip install -r requirements.txt")

    return all_ok

def main():
    """Función principal de diagnóstico."""
    logger.info("🔍 INICIANDO DIAGNÓSTICO DE LA APLICACIÓN")
    logger.info("=" * 50)

    checks = [
        ("Dependencias", check_dependencies),
        ("Variables de entorno", check_environment_variables),
        ("Credenciales de Google Cloud", check_google_credentials),
        ("Conexión con Dialogflow CX", check_dialogflow_connection),
        ("Request de prueba", test_simple_request)
    ]

    results = {}

    for check_name, check_func in checks:
        try:
            result = check_func()
            results[check_name] = result

            if result:
                logger.info(f"✅ {check_name}: OK")
            else:
                logger.error(f"❌ {check_name}: FALLÓ")

        except Exception as e:
            logger.error(f"❌ {check_name}: ERROR - {str(e)}")
            results[check_name] = False

        logger.info("-" * 30)

    # Resumen final
    logger.info("=== RESUMEN DEL DIAGNÓSTICO ===")
    passed = sum(results.values())
    total = len(results)

    for check_name, result in results.items():
        status = "✅ PASA" if result else "❌ FALLA"
        logger.info(f"{status}: {check_name}")

    logger.info(f"📊 Resultado: {passed}/{total} verificaciones pasaron")

    if passed == total:
        logger.info("🎉 ¡Todas las verificaciones pasaron! La aplicación debería funcionar correctamente.")
    else:
        logger.error("⚠️  Hay problemas que necesitan ser resueltos antes de ejecutar la aplicación.")

    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
