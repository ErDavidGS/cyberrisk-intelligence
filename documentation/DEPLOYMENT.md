# Despliegue académico en planes gratuitos

Estado al 1 de diciembre de 2026. Se autorizó la creación de un repositorio público nuevo y una instancia independiente de Neon Free. OAuth de GitHub quedó confirmado y se creó el repositorio. La CLI de Neon inició la autenticación para la instancia independiente. [Repositorio público](https://github.com/ErDavidGS/cyberrisk-intelligence)

| Servicio | Configuración preparada | Ingreso requerido |
|---|---|---|
| GitHub | Código, migraciones, workflows, dataset analítico y evidencias sanitizadas | Sesión de GitHub confirmada y repositorio público creado |
| Neon Free | Instancia independiente con `sslmode=require` o `verify-full` | OAuth y un proyecto en la organización con plan Free |
| Render Free | Blueprint `render.yaml`, FastAPI en `$PORT`, migraciones y `/health` | Acceso al repositorio y secretos iniciales |
| Vercel Hobby | Raíz `frontend/`, build de Vite y proxy API del mismo origen | Acceso al repositorio y orígenes HTTPS |
| Streamlit Community Cloud | Entrada `streamlit_app/app.py`, requisitos propios y secretos de ejemplo | Acceso al repositorio y URL de Render |

Vercel Hobby está orientado a uso personal y no comercial. Render Free puede hibernar tras inactividad. Neon ofrece un plan de coste cero y Streamlit Community Cloud ofrece alojamiento gratuito. Confirma planes y cuota de la cuenta antes de crear servicios. [Vercel Hobby](https://vercel.com/docs/plans/hobby) · [Render Free](https://render.com/docs/free) · [Neon Free](https://neon.com/pricing) · [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud)

El proceso de FastAPI en Render necesita alcanzar PostgreSQL para usuarios, permisos, bitácora y datos operativos. La instancia dedicada de Neon permite esa conexión por TLS con credenciales independientes. El despliegue externo parte de una base nueva con un administrador inicial nuevo y utiliza únicamente datos públicos o de demostración. La copia de Windows conserva su configuración y continúa sirviendo en loopback. La verificación externa se hará con HTTPS desde una sesión ajena a la red local.

## Configuración

1. Publica `cyberrisk-intelligence` en GitHub y conéctalo a los proveedores. Elige un proyecto Neon **Free** independiente para la entrega y conserva su URI TLS en los secretos del servicio. Usa el endpoint directo para migraciones y el pool de aplicación configurado en SQLAlchemy. El backend normaliza el esquema de URI de Neon a `postgresql+psycopg://`.
2. Crea el servicio Render desde el Blueprint con `plan: free`. Define `DATABASE_URL`, `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD`, `CORS_ORIGINS` y `FRONTEND_URL`. Render genera `JWT_SECRET` y `AUTOMATION_KEY`. Usa en CORS los orígenes HTTPS exactos del frontend. El proceso toma un bloqueo transaccional de PostgreSQL para aplicar Alembic e inicializa el administrador solo si la base está vacía.
3. Importa `frontend/` en Vercel Hobby. Configura `CYBERRISK_BACKEND_ORIGIN` con el origen HTTPS de Render y `VITE_STREAMLIT_URL` con el motor publicado. Deja `VITE_API_URL` vacío para usar las funciones de proxy. Las cookies `Secure`, `HttpOnly` y `SameSite=Strict` quedan en el origen del frontend. El navegador accede a `/api/v1/…` y `/health` desde el mismo sitio.
4. En Streamlit Community Cloud elige `streamlit_app/app.py`, Python 3.11 y el archivo de dependencias del directorio `streamlit_app/`. Configura `CYBERRISK_API_URL` como secreto con el origen HTTPS de FastAPI. Los visitantes consultan el catálogo público y el simulador. La consulta de inventario requiere una sesión de la API y el permiso `radar:read`.
5. Verifica la página React, `/docs`, `/health`, restauración de sesión con recarga, cambio de tema e idioma, chat, vínculo al motor y salud de Streamlit. Prueba desde la sesión de un usuario autorizado. Ejecuta JMeter exclusivamente contra la instancia de pruebas local.

## Variables

| Variable | Alcance | Uso |
|---|---|---|
| `DATABASE_URL` | Solo backend | PostgreSQL y opciones TLS |
| `JWT_SECRET`, `AUTOMATION_KEY` | Solo backend | Firma JWT y autorización de las automatizaciones n8n |
| `SEED_ADMIN_EMAIL`, `SEED_ADMIN_PASSWORD` | Solo backend | Inicialización de una base vacía |
| `CORS_ORIGINS`, `FRONTEND_URL` | Backend | Orígenes permitidos y enlaces de recuperación |
| `ASSISTANT_PROVIDER` | Backend | `deterministic`, `ollama` o `remote` |
| `ASSISTANT_REMOTE_URL`, `ASSISTANT_REMOTE_MODEL`, `ASSISTANT_REMOTE_KEY` | Solo backend | Endpoint HTTPS compatible con chat completions para explicar la fórmula pública |
| `AUDIT_CLIENT_IP` | Backend | `false` por defecto. Actívalo según la política local de privacidad y proxies |
| `CYBERRISK_BACKEND_ORIGIN` | Funciones Vercel | Origen HTTPS de FastAPI para el proxy |
| `VITE_STREAMLIT_URL`, `VITE_API_URL` | Público | Vínculo del motor y origen alternativo de API |
| `CYBERRISK_API_URL` | Streamlit | API a consultar mediante autenticación propia |

El entorno gratuito usa un solo proceso de API y límites de solicitudes en memoria. La opción `remote` requiere credencial y plan gratuitos autorizados. Los workflows y Ollama/LangFlow conservan su configuración propia. Consulta los [ejemplos del backend](../backend/.env.example), [n8n](../n8n/README.md) y [LangFlow](../langflow/README.md).
