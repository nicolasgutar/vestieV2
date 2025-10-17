# Demo AI Chat - Dialogflow CX

Una aplicación de demostración de chat AI usando Google Cloud Conversational Agents (Dialogflow CX) y Gradio.

## Características

- 🤖 Integración con Google Cloud Dialogflow CX
- 💬 Interfaz de chat intuitiva con Gradio
- 🔄 Gestión de sesiones
- ⚙️ Configuración mediante variables de entorno
- 📊 Información de sesión en tiempo real

## Instalación

### 1. Crear entorno virtual

```cmd
python -m venv venv
venv\Scripts\activate
```

### 2. Instalar dependencias

```cmd
pip install -r requirements.txt
```

### 3. Configurar variables de entorno

Edita el archivo `.env` con tus datos de GCP:

```env
PROJECT_ID=tu-project-id
LOCATION_ID=tu-location-id
AGENT_ID=tu-agent-id
LANGUAGE_CODE=es
```

### 4. Configurar autenticación GCP

Opción A - Archivo de credenciales:
```cmd
set GOOGLE_APPLICATION_CREDENTIALS=path\to\your\service-account-key.json
```

Opción B - gcloud CLI:
```cmd
gcloud auth application-default login
```

## Uso

### Ejecutar la aplicación

```cmd
python app.py
```

La aplicación se ejecutará en: http://127.0.0.1:7860

## Estructura del proyecto

```
cap/
├── app.py                 # Aplicación principal con Gradio
├── dialogflow_client.py   # Cliente para Dialogflow CX
├── requirements.txt       # Dependencias
├── .env                  # Variables de entorno
└── README.md             # Este archivo
```

## Configuración de GCP

1. Crear un proyecto en Google Cloud Console
2. Habilitar Dialogflow CX API
3. Crear un agente en Dialogflow CX
4. Configurar autenticación (Service Account o gcloud CLI)
5. Obtener PROJECT_ID, LOCATION_ID y AGENT_ID

## Solución de problemas

- **Error de autenticación**: Verifica que las credenciales estén configuradas correctamente
- **Error de conexión**: Revisa que el PROJECT_ID, LOCATION_ID y AGENT_ID sean correctos
- **Error de API**: Asegúrate de que Dialogflow CX API esté habilitada en tu proyecto
