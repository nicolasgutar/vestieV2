import gradio as gr
import logging
import time
import uuid
from typing import List, Tuple
from dialogflow_client import DialogflowCXChatbot
import config
import requests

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
        logger.info("Initializing ChatApp...")
        try:
            start_time = time.time()
            # Initialize WITHOUT user data (we'll use prompt template instead)
            self.chatbot = DialogflowCXChatbot()
            # Store user data separately for prompt template
            self.user_data = config.get_user_data()
            init_time = time.time() - start_time
            self.is_connected = True
            self.connection_status = "✅ Connected to Dialogflow CX"
            logger.info(f"ChatApp initialized successfully in {init_time:.2f}s")
            logger.info(f"User data loaded for template: {self.user_data}")

            # Notify the user_conversations service that a new session started
            try:
                self.notify_user_conversations()
            except Exception as e:
                logger.warning(f"Notification to user_conversations failed during init: {e}")

        except Exception as e:
            logger.error(f"Error initializing ChatApp: {str(e)}")
            logger.exception("Full stacktrace:")
            self.chatbot = None
            self.is_connected = False
            self.connection_status = f"❌ Connection error: {str(e)}"

    def _format_user_info(self, user_data: dict) -> str:
        """
        Format user data into a readable string for the prompt template.

        Args:
            user_data: Dictionary containing user information

        Returns:
            str: Formatted user information string
        """
        info_parts = []

        # Basic info
        if user_data.get('name'):
            info_parts.append(f"Name: {user_data['name']}")
        if user_data.get('user_id'):
            info_parts.append(f"User ID: {user_data['user_id']}")
        if user_data.get('email'):
            info_parts.append(f"Email: {user_data['email']}")

        # Membership and business info
        if user_data.get('membership_level'):
            info_parts.append(f"Membership Level: {user_data['membership_level']}")
        if user_data.get('business_industry'):
            info_parts.append(f"Business Industry: {user_data['business_industry']}")

        # Location and account info
        if user_data.get('location'):
            info_parts.append(f"Location: {user_data['location']}")
        if user_data.get('account_created'):
            info_parts.append(f"Account Created: {user_data['account_created']}")

        return "\n".join(info_parts)

    def _create_prompt_with_user_info(self, user_message: str) -> str:
        """
        Create a prompt that includes user information using the template.

        Args:
            user_message: The original user message

        Returns:
            str: Formatted prompt with user info and original message
        """
        user_info_formatted = self._format_user_info(self.user_data)

        prompt_template = """###

The following is the user related information. Use its name to refer to it and the rest of the information if relevant for the answer or for tool calling.

{user_info}

###

User prompt: {prompt}"""

        formatted_prompt = prompt_template.format(
            user_info=user_info_formatted,
            prompt=user_message
        )

        logger.debug(f"Prompt generado con user info:\n{formatted_prompt}")
        return formatted_prompt

    def notify_user_conversations(self):
        """Notify the external user_conversations service that a new session started.

        Sends a POST to /conversations/start with user_id, name, email and session_id.
        """
        if not config.NOTIFY_USER_CONVERSATIONS:
            logger.debug("Notifications to user_conversations are disabled in config.")
            return

        # Determine session_id: prefer chatbot.session_id, otherwise generate one for testing
        session_id = None
        if self.chatbot:
            session_id = getattr(self.chatbot, 'session_id', None)
        else:
            session_id = str(uuid.uuid4())
            logger.warning("No chatbot client available; generating a local session_id to notify user_conversations for testing.")

        try:
            url = f"{config.USER_CONVERSATIONS_URL.rstrip('/')}/conversations/start"
            payload = {
                "user_id": self.user_data.get("user_id"),
                "name": self.user_data.get("name"),
                "email": self.user_data.get("email"),
                "session_id": session_id
            }
            logger.info(f"Notificando user_conversations service -> {url} payload={payload}")
            resp = requests.post(url, json=payload, timeout=config.USER_CONVERSATIONS_TIMEOUT)

            if resp.status_code in (200, 201):
                logger.info(f"user_conversations registered successfully: {resp.status_code}")
            else:
                logger.warning(f"user_conversations returned {resp.status_code}: {resp.text}")

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to notify user_conversations service: {e}")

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
        logger.info(f"Processing user message: '{message}' (History: {len(history)} messages)")

        if not self.is_connected:
            bot_response = "❌ No connection to Dialogflow CX. Check your configuration."
            logger.warning("Chat attempt without Dialogflow CX connection")
        elif not message.strip():
            bot_response = "Please write a message."
            logger.warning("Empty message received")
        else:
            logger.info("Sending message to DialogflowCXChatbot with user template...")
            try:
                # Create prompt with user info template
                formatted_prompt = self._create_prompt_with_user_info(message.strip())

                # Send the formatted prompt instead of the original message
                bot_response = self.chatbot.detect_intent_text(formatted_prompt)
                logger.info("Response received from chatbot")
            except Exception as e:
                logger.error(f"Error getting chatbot response: {str(e)}")
                logger.exception("Full stacktrace:")
                bot_response = f"Internal error: {str(e)}"

        # Add ORIGINAL message to history (not the formatted prompt with user info)
        history.append((message, bot_response))

        total_time = time.time() - start_time
        logger.info(f"Interaction completed in {total_time:.2f}s")
        logger.info(f"Current history: {len(history)} messages")

        return "", history

    def clear_chat(self) -> Tuple[List, str]:
        """Clear chat history and reset session."""
        logger.info("Clearing chat and resetting session...")
        if self.chatbot:
            try:
                self.chatbot.reset_session()
                logger.info("Session reset successfully")

                # Notify user_conversations about the new session
                try:
                    self.notify_user_conversations()
                except Exception as e:
                    logger.warning(f"Notification to user_conversations failed during clear_chat: {e}")

                return [], "Chat cleared. New session started."
            except Exception as e:
                logger.error(f"Error resetting session: {str(e)}")
                return [], f"Error resetting session: {str(e)}"
        else:
            logger.warning("No chatbot available to reset")
            return [], "No active connection to reset."

    def switch_user_profile(self, profile_name: str) -> Tuple[List, str, str]:
        """
        Switch to a different user profile.

        Args:
            profile_name: Name of the profile to switch to

        Returns:
            Tuple of (cleared history, status message, session info)
        """
        logger.info(f"Switching to user profile: {profile_name}")

        if not self.is_connected:
            return [], "No active connection.", self.get_session_info()

        try:
            # Get the user data for the selected profile
            user_data = config.DEMO_USER_PROFILES.get(profile_name)

            if not user_data:
                logger.error(f"Profile not found: {profile_name}")
                return [], f"Profile '{profile_name}' not found.", self.get_session_info()

            # Update the local user data (for prompt template)
            self.user_data = user_data

            # Reset the session to start fresh
            self.chatbot.reset_session()

            # Notify the user_conversations service about the new session
            try:
                self.notify_user_conversations()
            except Exception as e:
                logger.warning(f"Notification to user_conversations failed during switch_user_profile: {e}")

            logger.info(f"Profile switched to: {profile_name}")
            status_msg = f"✅ Profile switched to: {user_data['name']} ({profile_name}). New session started."

            return [], status_msg, self.get_session_info()

        except Exception as e:
            logger.error(f"Error switching profile: {str(e)}")
            return [], f"Error switching profile: {str(e)}", self.get_session_info()

    def get_session_info(self) -> str:
        """Get current session information including user data."""
        logger.debug("Solicitando información de sesión...")
        if not self.is_connected:
            return "Not connected to Dialogflow CX"

        try:
            # Get session info from chatbot
            info = self.chatbot.get_session_info()

            # Use local user data for display
            user_data = self.user_data

            return f"""
**Session Information:**
- Project: `{info['project_id']}`
- Location: `{info['location_id']}`
- Agent: `{info['agent_id']}`
- Session ID: `{info['session_id']}`
- Language: `{info['language_code']}`

**User Data (Prompt Template):**
- User ID: `{user_data.get('user_id', 'N/A')}`
- Name: `{user_data.get('name', 'N/A')}`
- Email: `{user_data.get('email', 'N/A')}`
- Membership Level: `{user_data.get('membership_level', 'N/A')}`
- Business Industry: `{user_data.get('business_industry', 'N/A')}`
- Location: `{user_data.get('location', 'N/A')}`
- Account Created: `{user_data.get('account_created', 'N/A')}`

**Template Example:**
```
###
The following is the user related information...
Name: {user_data.get('name', 'N/A')}
Membership Level: {user_data.get('membership_level', 'N/A')}
Business Industry: {user_data.get('business_industry', 'N/A')}
###
User prompt: [user message]
```
            """
        except Exception as e:
            logger.error(f"Error obteniendo información de sesión: {str(e)}")
            return f"Error getting information: {str(e)}"

    def get_user_profiles_list(self) -> List[str]:
        """Get list of available user profiles."""
        return list(config.DEMO_USER_PROFILES.keys())

    def create_interface(self):
        """Create and return the Gradio interface."""
        logger.info("Creando interfaz Gradio...")
        with gr.Blocks(
                title="Demo AI Chat - Dialogflow CX with Prompt Template",
                theme=gr.themes.Soft(),
                css="""
            .chat-container { 
                max-height: 500px; 
                overflow-y: auto; 
            }
            .status-box { 
                padding: 12px; 
                border-radius: 8px; 
                margin: 10px 0; 
                font-weight: 500;
            }
            .status-connected { 
                background-color: #0d47a1; 
                color: #ffffff; 
                border: 2px solid #1565c0; 
                box-shadow: 0 2px 4px rgba(13, 71, 161, 0.3);
            }
            .status-error { 
                background-color: #c62828; 
                color: #ffffff; 
                border: 2px solid #d32f2f; 
                box-shadow: 0 2px 4px rgba(198, 40, 40, 0.3);
            }
            .user-profile { 
                background-color: #4a148c; 
                color: #ffffff; 
                padding: 12px; 
                border-radius: 8px; 
                margin: 10px 0; 
                border: 2px solid #6a1b9a;
                box-shadow: 0 2px 6px rgba(74, 20, 140, 0.4);
            }
            .session-info {
                background-color: #263238;
                color: #ffffff;
                padding: 10px;
                border-radius: 6px;
                border: 1px solid #37474f;
            }
            .config-info {
                background-color: #1b5e20;
                color: #ffffff;
                padding: 10px;
                border-radius: 6px;
                border: 1px solid #2e7d32;
            }
            """
        ) as interface:

            gr.Markdown("# 🤖 Demo AI Chat - Dialogflow CX")
            gr.Markdown("Demonstration with **Prompt Template**: User information included in the message")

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
                        label="Conversation",
                        height=400,
                        elem_classes=["chat-container"]
                    )

                    with gr.Row():
                        msg_input = gr.Textbox(
                            placeholder="Type your message here...",
                            label="Message",
                            scale=4
                        )
                        send_btn = gr.Button("Send", variant="primary", scale=1)

                    with gr.Row():
                        clear_btn = gr.Button("Clear Chat", variant="secondary")
                        refresh_btn = gr.Button("Refresh Info", variant="secondary")

                # Sidebar with session info and user profiles
                with gr.Column(scale=1):
                    gr.Markdown("### 👤 User Profile")
                    gr.Markdown(
                        "Select a user profile to simulate different use cases:",
                        elem_classes=["user-profile"]
                    )

                    user_profile_dropdown = gr.Dropdown(
                        choices=self.get_user_profiles_list(),
                        value=config.ACTIVE_USER_PROFILE,
                        label="User Profile",
                        interactive=True
                    )

                    switch_profile_btn = gr.Button("Switch Profile", variant="primary")

                    gr.Markdown("### 📊 Session Information")
                    session_info = gr.Markdown(
                        self.get_session_info(),
                        elem_classes=["session-info"]
                    )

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

            def log_switch_profile(profile_name):
                logger.debug(f"Evento switch profile activado: {profile_name}")
                return self.switch_user_profile(profile_name)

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

            switch_profile_btn.click(
                log_switch_profile,
                inputs=[user_profile_dropdown],
                outputs=[chatbot_display, status_display, session_info]
            )

        logger.info("Interfaz Gradio creada correctamente")
        return interface

def main():
    """Main function to run the chat application."""
    logger.info("=== INICIANDO APLICACIÓN DE CHAT ===")
    logger.info("Versión con Prompt Template - Información de usuario incluida en mensajes")

    app = ChatApp()
    interface = app.create_interface()

    # Launch the interface
    logger.info("Lanzando interfaz Gradio...")
    logger.info("URL: http://127.0.0.1:7860")
    logger.info("Logs se guardan en: dialogflow_chat.log")

    interface.launch(
        share=True,
        server_name="127.0.0.1",
        server_port=7860,
        show_error=True
    )

if __name__ == "__main__":
    main()
