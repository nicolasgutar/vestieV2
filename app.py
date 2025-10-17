import gradio as gr
import os
import logging
import time
from typing import List, Tuple
from dialogflow_client import DialogflowCXChatbot

# Configure logging for the main app
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('dialogflow_chat.log')
    ]
)
logger = logging.getLogger(__name__)

class ChatApp:
    def __init__(self):
        """Initialize the chat application."""
        logger.info("Inicializando ChatApp...")
        try:
            start_time = time.time()
            self.chatbot = DialogflowCXChatbot()
            init_time = time.time() - start_time
            self.is_connected = True
            self.connection_status = "✅ Conectado a Dialogflow CX"
            logger.info(f"ChatApp inicializada correctamente en {init_time:.2f}s")
        except Exception as e:
            logger.error(f"Error inicializando ChatApp: {str(e)}")
            logger.exception("Stacktrace completo:")
            self.chatbot = None
            self.is_connected = False
            self.connection_status = f"❌ Error de conexión: {str(e)}"

    def chat_response(self, message: str, history: List[Tuple[str, str]]) -> Tuple[str, List[Tuple[str, str]]]:
        """
        Process chat message and return response with updated history.

        Args:
            message (str): User's input message
            history (List[Tuple[str, str]]): Chat history as list of (user_msg, bot_msg) tuples

        Returns:
            Tuple[str, List[Tuple[str, str]]]: Empty string and updated history
        """
        start_time = time.time()
        logger.info(f"Procesando mensaje del usuario: '{message}' (Historia: {len(history)} mensajes)")

        if not self.is_connected:
            bot_response = "❌ No hay conexión con Dialogflow CX. Verifica tu configuración."
            logger.warning("Intento de chat sin conexión a Dialogflow CX")
        elif not message.strip():
            bot_response = "Por favor, escribe un mensaje."
            logger.warning("Mensaje vacío recibido")
        else:
            logger.info("Enviando mensaje a DialogflowCXChatbot...")
            try:
                bot_response = self.chatbot.detect_intent_text(message.strip())
                logger.info("Respuesta recibida del chatbot")
            except Exception as e:
                logger.error(f"Error obteniendo respuesta del chatbot: {str(e)}")
                logger.exception("Stacktrace completo:")
                bot_response = f"Error interno: {str(e)}"

        # Add to history
        history.append([message, bot_response])

        total_time = time.time() - start_time
        logger.info(f"Interacción completada en {total_time:.2f}s")
        logger.info(f"Historia actual: {len(history)} mensajes")

        return "", history

    def clear_chat(self) -> Tuple[List, str]:
        """Clear chat history and reset session."""
        logger.info("Limpiando chat y reiniciando sesión...")
        if self.chatbot:
            try:
                self.chatbot.reset_session()
                logger.info("Sesión reiniciada correctamente")
                return [], "Chat reiniciado. Nueva sesión iniciada."
            except Exception as e:
                logger.error(f"Error reiniciando sesión: {str(e)}")
                return [], f"Error reiniciando sesión: {str(e)}"
        else:
            logger.warning("No hay chatbot disponible para reiniciar")
            return [], "No hay conexión activa para reiniciar."

    def get_session_info(self) -> str:
        """Get current session information."""
        logger.debug("Solicitando información de sesión...")
        if not self.is_connected:
            return "No conectado a Dialogflow CX"

        try:
            info = self.chatbot.get_session_info()
            return f"""
**Información de la Sesión:**
- Proyecto: `{info['project_id']}`
- Ubicación: `{info['location_id']}`
- Agente: `{info['agent_id']}`
- ID de Sesión: `{info['session_id']}`
- Idioma: `{info['language_code']}`
            """
        except Exception as e:
            logger.error(f"Error obteniendo información de sesión: {str(e)}")
            return f"Error obteniendo información: {str(e)}"

    def create_interface(self):
        """Create and return the Gradio interface."""
        logger.info("Creando interfaz Gradio...")
        with gr.Blocks(
            title="Demo AI Chat - Dialogflow CX",
            theme=gr.themes.Soft(),
            css="""
            .chat-container { max-height: 500px; overflow-y: auto; }
            .status-box { padding: 10px; border-radius: 5px; margin: 10px 0; }
            .status-connected { background-color: #d4edda; border: 1px solid #c3e6cb; }
            .status-error { background-color: #f8d7da; border: 1px solid #f5c6cb; }
            """
        ) as interface:

            gr.Markdown("# 🤖 Demo AI Chat - Dialogflow CX")
            gr.Markdown("Aplicación de demostración usando Google Cloud Conversational Agents")

            # Connection status
            with gr.Row():
                status_display = gr.Markdown(
                    self.connection_status,
                    elem_classes=["status-connected" if self.is_connected else "status-error"]
                )

            # Main chat interface
            with gr.Row():
                with gr.Column(scale=3):
                    chatbot_display = gr.Chatbot(
                        label="Conversación",
                        height=400,
                        elem_classes=["chat-container"]
                    )

                    with gr.Row():
                        msg_input = gr.Textbox(
                            placeholder="Escribe tu mensaje aquí...",
                            label="Mensaje",
                            scale=4
                        )
                        send_btn = gr.Button("Enviar", variant="primary", scale=1)

                    with gr.Row():
                        clear_btn = gr.Button("Limpiar Chat", variant="secondary")
                        refresh_btn = gr.Button("Actualizar Estado", variant="secondary")

                # Sidebar with session info
                with gr.Column(scale=1):
                    gr.Markdown("### 📊 Información de Sesión")
                    session_info = gr.Markdown(self.get_session_info())

                    gr.Markdown("### ⚙️ Configuración")
                    gr.Markdown("""
                    **Variables de entorno requeridas:**
                    - `PROJECT_ID`: ID del proyecto GCP
                    - `LOCATION_ID`: Región del agente
                    - `AGENT_ID`: ID del agente Dialogflow CX
                    - `LANGUAGE_CODE`: Código de idioma (opcional)
                    
                    **Autenticación:**
                    - Configura `GOOGLE_APPLICATION_CREDENTIALS` o
                    - Usa gcloud auth application-default login
                    
                    **Logs:**
                    - Console output para debug en tiempo real
                    - Archivo `dialogflow_chat.log` para análisis detallado
                    """)

            # Event handlers with logging
            def log_submit(message, history):
                logger.debug("Evento submit activado")
                return self.chat_response(message, history)

            def log_click(message, history):
                logger.debug("Evento click activado")
                return self.chat_response(message, history)

            def log_clear():
                logger.debug("Evento clear activado")
                return self.clear_chat()

            def log_refresh():
                logger.debug("Evento refresh activado")
                return self.get_session_info()

            msg_input.submit(
                log_submit,
                inputs=[msg_input, chatbot_display],
                outputs=[msg_input, chatbot_display]
            )

            send_btn.click(
                log_click,
                inputs=[msg_input, chatbot_display],
                outputs=[msg_input, chatbot_display]
            )

            clear_btn.click(
                log_clear,
                outputs=[chatbot_display, status_display]
            )

            refresh_btn.click(
                log_refresh,
                outputs=session_info
            )

        logger.info("Interfaz Gradio creada correctamente")
        return interface

def main():
    """Main function to run the chat application."""
    logger.info("=== INICIANDO APLICACIÓN DE CHAT ===")
    logger.info("Versión con logging detallado para diagnóstico")

    app = ChatApp()
    interface = app.create_interface()

    # Launch the interface
    logger.info("Lanzando interfaz Gradio...")
    logger.info("URL: http://127.0.0.1:7860")
    logger.info("Logs se guardan en: dialogflow_chat.log")

    interface.launch(
        share=False,
        server_name="127.0.0.1",
        server_port=7860,
        show_error=True
    )

if __name__ == "__main__":
    main()
