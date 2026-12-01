# API REST / OpenAPI

Swagger en `http://127.0.0.1:8000/docs`. Las rutas `/api/v1` (salvo login/recovery/refresh/servicio técnico) usan `Authorization: Bearer <ACCESS_TOKEN>` y validan sesión y permiso RBAC.

| Método | Ruta | Función |
|---|---|---|
| GET | `/health` | Salud de la API |
| POST | `/api/v1/auth/login` | Token temporal + refresh cookie HttpOnly |
| POST | `/api/v1/auth/refresh` | Rotación de refresh, nuevo access token |
| POST | `/api/v1/auth/logout` | Revocación de sesión |
| GET | `/api/v1/auth/me` | Perfil y permisos |
| POST | `/api/v1/auth/recover` | Enlace de recuperación con SMTP configurado |
| POST | `/api/v1/auth/reset` | Restablecer contraseña por token de uso único |
| GET, POST | `/api/v1/access/users` | Usuarios, permisos especiales |
| PATCH | `/api/v1/access/users/{id}` | Perfil, rol, estado, revocar sesiones |
| GET | `/api/v1/access/roles` | Roles y permisos configurados |
| PUT | `/api/v1/access/roles/{id}/permissions` | Cambios RBAC |
| GET | `/api/v1/dashboard` | KPIs y riesgos registrados |
| GET | `/api/v1/radar` | Correlación KEV/EPSS/inventario |
| POST | `/api/v1/radar/sync` | Consulta remota oficial y persistencia |
| GET | `/api/v1/risk/history` | Evaluaciones anteriores |
| GET, POST | `/api/v1/resources/{resource}` | Lectura y creación de recursos autorizados |
| GET, PATCH, DELETE | `/api/v1/resources/{resource}/{id}` | Detalle, cambio, borrado permitido |
| POST | `/api/v1/inventory/import-csv` | Importación de activos |
| GET | `/api/v1/inventory/export-csv` | Exportación inventario |
| POST | `/api/v1/navigation` | Registro entrada/salida SPA |
| GET | `/api/v1/audit` | Bitácora filtrable |
| POST | `/api/v1/reports/generate` | PDF/Word/Excel |
| GET | `/api/v1/integrations/health` | Estado real de n8n/LangFlow/Ollama |
| POST | `/api/v1/automation/execute` | Correlación on-demand con RBAC |
| POST | `/api/v1/integrations/daily-sync` | Workflow n8n (X-Automation-Key) |
| POST | `/api/v1/integrations/scheduled-report` | Exportación automática PDF en backend/exports |
| POST | `/api/v1/ai/ask` | LangChain con Ollama y contexto real |
| POST | `/api/v1/ai/langflow/run` | Ejecución en instancia real LangFlow |

`/api/v1/resources/{resource}` acepta: `assets`, `vulnerabilities`, `asset_vulnerabilities`, `alerts`, `incidents`, `tickets`, `notifications`, `sync_runs`, `automation_runs`, `risk_evaluations`, `kev_entries`, `epss_scores`, `settings`. Los catálogos oficiales e históricos son **solo lectura** desde ese endpoint.

Para reportes: `{"kind":"operational|management|audit","format":"pdf|docx|xlsx","date_from":null,"date_to":null}`. Para sincronizar: `POST /api/v1/radar/sync` con token autorizado. Para asociación CVE: `POST /api/v1/resources/asset_vulnerabilities` con `{"asset_id":1,"vulnerability_id":2}`. Los clientes no deben suponer que la API pública detecta qué versiones de activos tienen CVE.
# Extensiones CASO08

- `POST /api/v1/ai/chat` recibe `question`, `language` (`es` o `en`) y `channel` (`text` o `voice`). Requiere `ai:create`. Cada consulta de datos usa el permiso de lectura del módulo. Devuelve `provider`, `mode`, `answer` y `source`.
- `GET /api/v1/science/findings` requiere `radar:read`. Acepta `cve`, `asset_id`, `priority` y `format=json|csv`. Devuelve procedencia y una ventana de hasta 1 500 asociaciones. Registra lecturas y exportaciones de Streamlit.
- `GET /api/v1/audit` admite `search` y devuelve `page`, `page_size` y `total`, además de los filtros por usuario, fecha, módulo, acción y resultado. Los nuevos eventos incluyen método HTTP, código y correlación.
- `POST /api/v1/reports/generate` acepta `language=es|en`. El valor predeterminado de API conserva la exportación anterior en inglés.

