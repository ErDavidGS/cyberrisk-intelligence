# Matriz de trazabilidad CASO08 + prompt de ampliación

Los requisitos CASO08 se distinguen con `CASO`; los del prompt maestro de ampliación con `EXT`. `IMPLEMENTADO` significa código presente (no ejecución de un servicio externo). `PENDIENTE VERIFICACIÓN` requiere instalación/integración.

| ID | Origen | Requisito | Código/entregable | Estado |
|---|---|---|---|---|
| C01 | CASO | Radar KEV presentes en inventario | `integrations/sources.py`, `services/radar.py`, `api/radar.py` | IMPLEMENTADO; pendiente sincronización real |
| C02 | CASO | EPSS FIRST por CVE | `integrations/sources.py`, `models/entities.py` | IMPLEMENTADO; pendiente API real |
| C03 | CASO | Cron diario automatizado | `n8n/01_Daily_CISA_KEV_FIRST_EPSS.json`, `scripts/sync_once.py` | IMPLEMENTADO; pendiente n8n/Task Scheduler |
| C04 | CASO | `vulnerabilities`, `kev_entries`, `epss_scores` | `models/entities.py`, `database/schema.sql`, `alembic/` | IMPLEMENTADO; pendiente PostgreSQL |
| C05 | CASO | Alerta urgente + ticket + bitácora | `services/radar.py`, `audit/events.py` | IMPLEMENTADO; prueba de idempotencia aprobada |
| C06 | CASO | APIs públicas gratuitas, sin LLM requerido | GET CISA KEV, GET FIRST EPSS, reglas locales | IMPLEMENTADO; pendiente red externa |
| E01 | EXT | Backend modular FastAPI REST | `backend/app/api`, `services`, `models`, `core` | IMPLEMENTADO; pruebas parciales |
| E02 | EXT | Frontend React + TS + Vite | `frontend/src` | IMPLEMENTADO; build pendiente npm |
| E03 | EXT | PostgreSQL + SQLAlchemy + Alembic | `core/database.py`, `database`, `alembic` | IMPLEMENTADO; PostgreSQL pendiente |
| E04 | EXT | Usuarios / roles / permisos / sesiones | `api/auth.py`, `core/security.py`, `services/seed.py` | IMPLEMENTADO; pruebas parciales |
| E05 | EXT | Bitácora frontend/backend con filtros | `api/resources.py`, `audit/events.py` | IMPLEMENTADO; pruebas parciales |
| E06 | EXT | Alertas, incidentes, tickets y notificaciones | `api/resources.py`, `services/radar.py` | IMPLEMENTADO; pruebas parciales |
| E07 | EXT | Dashboards operativos/ejecutivos | `api/radar.py`, `frontend/src/pages/Dashboard.tsx` | IMPLEMENTADO; build pendiente |
| E08 | EXT | Reportes PDF / Word / Excel | `reports/generator.py`, `api/reports.py` | IMPLEMENTADO; 3 formatos probados |
| E09 | EXT | Workflows n8n importables | `n8n/*.json` | PREPARADOS; importar/probar en n8n |
| E10 | EXT | LangChain + Ollama | `ai/assistant.py`, `api/integrations.py` | IMPLEMENTADO; instalar/revisar LLM |
| E11 | EXT | LangFlow ejecutable por API | `api/integrations.py`, `langflow/*.json` | API IMPLEMENTADA; blueprint no verificado |
| E12 | EXT | Configuración Windows sin Docker | `tools/*.ps1`, `documentation/INSTALL_WINDOWS.md` | ESCRITO; instalación real pendiente |
| E13 | EXT | Docker Compose opcional | `deployment/docker-compose.yml` | ESCRITO; ejecución pendiente |
| E14 | EXT | Pruebas de backend/frontend/seguridad | `backend/tests`, `frontend/src/pages/config.test.ts` | 9 pruebas backend OK, frontend pendiente |

No se atribuye al proyecto un porcentaje de cobertura en producción ni resultados de pruebas no ejecutadas. El reporte técnico está en `documentation/VERIFICATION.md`.


## Ampliación de requisitos JMeter — noviembre 2026

| ID | Origen | Requisito | Entregable | Estado |
|---|---|---|---|---|
| J01 | Exigencia docente | Uso de JMeter conectado a PostgreSQL | `jmeter/planes/01_PostgreSQL_JDBC.jmx` + instalador pgJDBC | Plan implementado; ejecución JDBC real pendiente |
| J02 | Exigencia docente | Uso de JMeter con módulos de la aplicación | `jmeter/planes/02_Modulos_API.jmx` (10 módulos) | Plan implementado; ejecución real pendiente |
| J03 | Exigencia docente | Variar N hilos concurrentes | `jmeter/planes/03_Radar_Critico_N.jmx` + `ejecutar_escalones.ps1` | Automatización implementada; ejecutar en Windows |
| J04 | Exigencia docente | Hallar N máximo con 0 % de errores | `analizar_resultados.py`, tres repeticiones, refinamiento entre niveles | Analizador probado con fixtures, N real pendiente |
| J05 | Exigencia docente | Capturas JMeter en fondo claro, con ensayos intermedios | `abrir_jmeter_claro.ps1`, `capturar_jmeter.ps1`, `CHECKLIST_ENTREGA.md` | Herramientas preparadas; capturas reales pendientes |
| J06 | Ingeniería de rendimiento | Evitar consulta por CVE al renderizar radar | `backend/app/services/radar.py` + `tests/test_load_suite.py` | Optimización implementada y test aprobada |
