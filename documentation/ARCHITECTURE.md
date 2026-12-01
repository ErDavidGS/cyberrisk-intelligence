# Arquitectura técnica y decisiones del caso

## Fuente del caso

CASO08, una lámina de una página, solicita un radar de explotación activa KEV/EPSS que observe vulnerabilidades presentes en el entorno propio. Indica cron diario, HTTP CISA KEV JSON + FIRST EPSS API, normalización y código de correlación de inventario, alerta urgente, ticket y bitácora; menciona `vulnerabilities`, `kev_entries`, `epss_scores`, n8n y pandas, sin exigir LLM.

## Arquitectura de módulos

```mermaid
flowchart TD
  U[React TypeScript Vite] -->|JWT bearer| A[FastAPI REST / RBAC]
  S[Streamlit Scientific Engine] -->|JWT propio del usuario| A
  S --> P[Política de riesgo compartida en app.risk]
  R --> P
  A --> B[(PostgreSQL / SQLAlchemy / Alembic)]
  A --> R[Risk rules & idempotent correlation]
  R --> B
  R --> C[CISA KEV JSON]
  R --> F[FIRST EPSS lookup API]
  N[n8n scheduled triggers] -->|Automation secret| A
  W[Windows Scheduler alternative] --> R
  A --> REP[PDF Word Excel]
  A --> LC[LangChain]
  LC --> O[Ollama local model]
  A --> LF[LangFlow remote API]
  A --> AU[Audit trail]
  AU --> B
```

## Negocio y semántica

KEV = pertenencia a catálogo de explotación observada. EPSS = probabilidad estimada durante los próximos 30 días. No son equivalentes, no se derivan uno del otro, ni se infiere una vulnerabilidad de un activo por una API pública; la asociación proviene del inventario organizacional. El modelo no se considera una fuente de verdad. Los `null` de EPSS permanecen nulos.

Se importan entradas KEV de un JSON oficial completo. La API de FIRST se usa para el conjunto de CVE del inventario. Se conserva el histórico por `cve_id,score_date`. Alertas y tickets comparten la clave `origen:asset_id:CVE`. FastAPI y Streamlit usan `backend/app/risk.py` para calcular la política local. El asistente consulta cada módulo con su permiso y registra el canal de interacción. Los proveedores generativos del CyberRisk Assistant reciben únicamente la explicación pública de la fórmula.

## Seguridad

`Auth` PBKDF2-SHA256 salted, tokens JWT HS256 firmados con clave privada, sesiones revocables. Access token en memoria JS; refresh token HttpOnly, SameSite strict, Secure si APP_ENV=production. RBAC verificado por backend y no sólo por la navegación. Cookies de refresh rotadas; header `Origin` validado. Acciones administrativas dejan bitácora sin contraseñas/tokens. CSRF en POST refresh mitigado por SameSite y verificación Origin; reverse proxy TLS requerido en producción.

## Base de datos

22 entidades, relaciones e índices declarados en `backend/app/models/entities.py`; `database/schema.sql` se generó de ese metadata, pero el mecanismo preferido es Alembic. La migración inicial representa ese metadata y la ruta para cambios futuros es crear nuevas revisiones Alembic. `database/ERD.md` detalla relaciones.

## Limitaciones de diseño

- Rate limiting de login en memoria por proceso; usar Redis o gateway en arquitectura multi-instancia.
- Los eventos de salida frontend son de mejor esfuerzo. No se infiere cierre del navegador como evento garantizado.
- LangFlow tiene un blueprint y endpoint reales pero requiere adaptar/importar en una instancia de su versión.
- La fuente de datos debe ser accesible por HTTPS. Fallas quedan guardadas sin rellenar información falsa.
- El motor de notificación actual es interno a la plataforma; el correo de recuperación requiere SMTP configurado.
- CSV importa inventario, no confirma existencia/exposición; debe validarse contra scanners autorizados.
- No se ofrece análisis ofensivo ni escaneo intrusivo.
