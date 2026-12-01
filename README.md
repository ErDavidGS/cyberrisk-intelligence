# CyberRisk Intelligence Platform — CASO08

![Windows local verificado](https://img.shields.io/badge/Windows-local%20verificado-14744b) ![PostgreSQL 18.3 local](https://img.shields.io/badge/PostgreSQL-18.3%20local-336791) ![Apache JMeter 5.6.3](https://img.shields.io/badge/JMeter-5.6.3%20medido-a43655)

Plataforma académica para correlacionar las vulnerabilidades del inventario autorizado con el catálogo CISA KEV y las puntuaciones FIRST EPSS. Incluye un Radar, alertas, tickets de remediación, tableros, reportes, auditoría y un motor científico complementario.

La lámina CASO08 propone un cruce diario del inventario con CISA y FIRST, seguido de alertas, tickets y bitácora. La implementación conserva ese flujo y aplica como política local la fórmula de priorización que documenta el proyecto. Consulta el [informe de verificación](documentation/VERIFICATION.md), la [matriz de siete requisitos](documentation/ACADEMIC.md) y las [evidencias](documentation/evidence/README.md).

## Arquitectura

```mermaid
flowchart LR
  React[React · TypeScript · Vite] --> API[FastAPI · JWT · RBAC]
  Streamlit[Streamlit · Motor Científico] -->|Inventario autorizado| API
  API --> PostgreSQL[(PostgreSQL · SQLAlchemy · Alembic)]
  API --> Risk[Política de riesgo Python]
  Streamlit --> Risk
  API --> CISA[CISA KEV]
  API --> FIRST[FIRST EPSS]
  API --> Reportes[PDF · Word · Excel]
  n8n[n8n opcional] --> API
  API --> Asistente[Asistente por reglas]
  API -.-> IA[Ollama · LangChain · LangFlow]
```

## Arranque nativo en Windows

Instala Python 3.11 en `PATH`, Node.js 22 o superior y PostgreSQL. Crea una base y un usuario de aplicación según la [guía Windows](documentation/INSTALL_WINDOWS.md). Java 17 o superior se usa con JMeter. Desde la carpeta del proyecto ejecuta:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\setup_windows.ps1
powershell -ExecutionPolicy Bypass -File .\tools\start_all.ps1
```

El instalador configura credenciales iniciales cuando falta `backend/.env`. Un entorno existente conserva el archivo y sus cuentas. El arranque verifica la base, aplica Alembic, inicia los tres servicios y registra sus procesos en `.runtime/services.json`.

| Servicio | URL local |
|---|---|
| React | <http://127.0.0.1:5173> |
| Swagger | <http://127.0.0.1:8000/docs> |
| Salud de FastAPI y PostgreSQL | <http://127.0.0.1:8000/health> |
| Motor Científico | <http://127.0.0.1:8501> |

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\verify_all.ps1
powershell -ExecutionPolicy Bypass -File .\tools\stop_all.ps1
```

Consulta [.env.example](backend/.env.example) y la [guía de despliegue](documentation/DEPLOYMENT.md) para configurar variables. Docker Compose continúa disponible para desarrollo local con TLS gestionado por el despliegue que lo necesite.

## Uso

- **Radar.** Vincula activos con CVE comprobadas por tu organización. Sincroniza las fuentes y consulta los hallazgos priorizados. Una entrada KEV o una puntuación EPSS alta puede activar remediación según las reglas del sistema.
- **Temas e idioma.** Cambia desde el encabezado o la pantalla de ingreso. El idioma inicial es español y el tema inicial respeta el sistema. Las preferencias se guardan en el navegador.
- **CyberRisk Assistant.** Escríbele o usa el micrófono. Edita la transcripción antes de enviarla y usa los botones de reproducción y parada. El servicio reconoce la función de voz del navegador en HTTPS o localhost y mantiene el chat escrito disponible. La interfaz identifica el motor de reglas o el proveedor configurado.
- **Auditoría.** Los usuarios autorizados pueden filtrar y exportar desde Reportes. Se registran operación, resultado, identificador de correlación y metadatos HTTP. El chat por voz o texto registra el canal, idioma y proveedor.
- **Motor Científico.** Abre Streamlit desde el encabezado para simular escenarios, consultar el catálogo público o iniciar sesión para analizar y exportar el inventario autorizado.

## Metodología y datos

`riesgo = 50 × indicador KEV + 25 × EPSS + 1.5 × CVSS + 2 × criticidad del activo`. La puntuación se acota entre 0 y 100. KEV o un score de al menos 80 es crítico, al menos 55 es alto, al menos 30 es medio y el resto es bajo. EPSS y CVSS ausentes se conservan como datos ausentes y aportan cero puntos. Con los intervalos válidos actuales, un hallazgo sin KEV puede alcanzar hasta 50 y uno con KEV se clasifica como crítico. El umbral alto se conserva por compatibilidad con la política documentada.

El [dataset analítico](datasets/processed/kev_epss.csv) contiene 1 810 coincidencias entre CISA KEV y FIRST EPSS. La reproducción desde una carpeta limpia volvió a obtener los mismos hashes. La [documentación de datos](datasets/README.md) identifica las fuentes y licencias. El dataset original de investigación sigue sin identificar.

## Pruebas y servicios externos

```powershell
python datasets/build_dataset.py --verify
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
cd ..\frontend
npm.cmd ci
npm.cmd run build
npm.cmd run test
```

La [guía JMeter](jmeter/GUIA_JMETER.md) incluye las pruebas JDBC, diez módulos API, medición escalonada del Radar y apertura en modo claro. Los resultados reales de Windows se resumen en [Verificación](documentation/VERIFICATION.md). GitHub Actions ejecuta las comprobaciones de React, FastAPI, migraciones PostgreSQL y Streamlit cuando se publique el workflow.

El código, las evidencias y el dataset analítico están en el [repositorio público de GitHub](https://github.com/ErDavidGS/cyberrisk-intelligence). PostgreSQL remoto ya funciona por TLS en una instancia Neon Free independiente con tres activos de demostración. React, FastAPI y Streamlit siguen disponibles en Windows. La [guía de despliegue](documentation/DEPLOYMENT.md) registra el estado de los servicios externos y los permisos pendientes de CI. [Asistente por reglas](documentation/API_CATALOG.md) · [n8n](n8n/README.md) · [LangFlow](langflow/README.md)

## Estructura

| Directorio | Contenido |
|---|---|
| `backend/` | FastAPI, seguridad, persistencia, algoritmo, migraciones y pruebas |
| `frontend/` | React, localización, temas, voz y configuración de Vercel |
| `streamlit_app/` | Interfaz científica y requisitos específicos |
| `datasets/` | Datos públicos, manifiesto y script reproducible |
| `jmeter/` | Planes, scripts y guías para reproducir mediciones locales |
| `tools/` | Instalación, arranque, verificación y pruebas de navegador |
| `documentation/`, `database/`, `deployment/` | Arquitectura, catálogos, esquema y configuración de despliegue |
