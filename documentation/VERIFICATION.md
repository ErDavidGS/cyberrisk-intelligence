# Verificación de CASO08 en Windows — 1 de diciembre de 2026

## Verificación final

| Verificación | Resultado |
|---|---|
| Cuenta administrativa original | Una cuenta `superadmin` activa. La contraseña de configuración no coincide con la vigente. La recuperación por consola se probó con una cuenta de prueba y conserva el identificador y los permisos. No se ejecutó sobre la cuenta original. |
| Pytest y Vitest | **22 pruebas Python y 7 Vitest** aprobadas. Las pruebas anteriores siguen incluidas. TypeScript y Vite completaron el build. |
| Revisión de interfaz | **96 comprobaciones** de 24 módulos en español e inglés, con tema claro y oscuro. Login sin desplazamiento vertical a 1366 × 768 y cinco vistas sin desbordamiento horizontal a 390 × 844. |
| Chatbot escrito | Siete consultas reales sobre CVE, activos, alertas, tickets, riesgos y metodología contra PostgreSQL de QA. En cada respuesta se comprobó el canal `text` mediante correlación con la bitácora. |
| Voz y Ollama | Edge nativo reconoce la API Web Speech y quedó preparado para la prueba con un micrófono físico. Se aprobaron pruebas con dobles. Ollama no respondió en localhost y se usó el asistente por reglas. |
| Motor científico | El flujo de Edge descargó un CSV autorizado. Con los valores de una fila exportada, el simulador Streamlit produjo la misma puntuación que FastAPI. |
| Dataset | Desde una clonación pública sin credenciales, `python datasets/build_dataset.py --verify` descargó el EPSS fechado del origen y reprodujo el SHA-256 del CSV analítico de 1 810 filas. |
| JMeter | Captura del reporte nativo en fondo claro al cargar `N25_R2.jtl`, 1 506 muestras y 0 % de errores. Las campañas originales permanecen disponibles. |
| Arranque Windows | Se reinició la aplicación y se verificó HTTP 200 en los tres servicios. El hash de `backend/.env` no cambió. |
| Neon Free | PostgreSQL 18.7 independiente, TLS negociado y migración `0002_audit_http`. Tres activos de demostración con CVE y EPSS públicos. FastAPI en modo producción pasó salud, Swagger, CORS, cookies seguras, login, consulta científica, chat y auditoría contra Neon en una prueba ASGI local. |
| GitHub | Código, dataset y evidencias publicados y accesibles mediante clonación anónima. La sesión autorizada permite publicar el código. El permiso `workflow` pendiente impide ejecutar GitHub Actions. |

Las capturas seleccionadas, el informe de interfaz y los agregados están en [Evidencias](evidence/README.md). La recuperación se documenta en la [guía Windows](INSTALL_WINDOWS.md#recuperar-una-cuenta-administrativa-existente).

La copia inicial ejecutaba un backend y un frontend separados y tenía PostgreSQL 18.3 en la revisión `0001_initial`. La entrega agrega Streamlit, temas y localización, voz y escritura para el asistente, auditoría HTTP, datos reproducibles y preparación de hosting. El [estado académico](ACADEMIC.md) distingue la verificación local del acceso externo pendiente.

## Resultados de la fase inicial

| Verificación | Comando o evidencia | Resultado |
|---|---|---|
| Arranque Windows | `tools/start_all.ps1 -NoBrowser` y `tools/verify_all.ps1` | React 5173, API 8000 con `/health`, Streamlit 8501 con `/_stcore/health`. HTTP 200 en los tres |
| Instalador Windows | `tools/setup_windows.ps1` y `npm ci` | Instalación repetida sobre el entorno existente. `backend/.env` conservó su hash |
| Reinicio y persistencia | `tools/stop_all.ps1`, `tools/start_all.ps1`, `COUNT(*)` sobre `audit_logs` antes y después | 51 / 51 eventos en el PostgreSQL existente |
| PostgreSQL local | `SHOW server_version`, `alembic upgrade head`, `alembic current`, `alembic check` | 18.3, `0002_audit_http` y sin diferencias pendientes entre modelos y esquema |
| FastAPI y motor | `.venv/Scripts/python.exe -m pytest -q`, desde `backend/` | 21 pruebas aprobadas. Incluye CRUD, sesiones y RBAC, sync, documentos, auditoría, cálculo y Streamlit AppTest. La suite unitaria de API usa SQLite aislado. Edge y JMeter probaron PostgreSQL real |
| React | `npm.cmd run build` y `npm.cmd run test`, desde `frontend/` | TypeScript y build Vite aprobados. Vitest pasó las dos pruebas existentes |
| Navegador y datos persistidos | `backend/.venv/Scripts/python.exe tools/verify_browser.py` | Edge completó ingreso, temas, idiomas, recarga, activo, CVE, asociación, Radar, alertas, chat, error de permiso de voz, auditoría, PDF, Streamlit, CSV y salida |
| Voz | Web Speech dobles de reconocimiento y síntesis inyectados en Edge | Se verificaron transcripción editable, permisos denegados, envío con canal `voice`, reproducción y parada. Falta prueba física con micrófono y salida de audio |
| Fuentes oficiales | `get_kev()` y `get_epss([cve])` mediante una consulta de solo lectura | CISA directo devolvió 1 810 entradas de `2026.11.30`. FIRST devolvió un score oficial del `2026-12-01` |
| Dataset | `python datasets/build_dataset.py --verify` | Hashes coinciden. 416 103 scores EPSS y 1 810 coincidencias con el catálogo KEV |
| Dependencias | `npm audit` y `python -m pip_audit` | Cero avisos conocidos en los entornos revisados después de actualizar Vitest y setuptools |
| Árbol de publicación | `git ls-files --others --exclude-standard` sobre un repositorio de inspección aislado, búsqueda de firmas y comparación con secretos locales | Cero coincidencias en los archivos candidatos. Los datos CISA y el manifiesto se incluyen |
| Proveedores opcionales | Pruebas del asistente determinista y revisión de configuración | Ollama, LangFlow, n8n, SMTP y modelo remoto requieren sus propios servicios. Las pruebas de esta entrega usaron el asistente por reglas |

El flujo Edge usa una base PostgreSQL local con un esquema QA aislado. `backend/scripts/qa_server.py` valida hashes y reproduce datos oficiales congelados para las sincronizaciones de pruebas. Las creaciones de inventario de pruebas quedan en ese esquema. Para reproducir el flujo, inicia `python -m scripts.qa_server` desde `backend/` y conecta Vite en 5174 y Streamlit en 8502 a `http://127.0.0.1:8001`. Las capturas reales de los dos temas y del informe HTML están en `.runtime/browser-evidence/`.

## Apache JMeter 5.6.3

Se usó Java 17, pgJDBC 42.7.11 y PostgreSQL 18.3. `jmeter/tools/ejecutar_escalones.ps1` ejecutó JDBC, los diez módulos HTTP y el Radar contra el esquema QA local. La rampa fue de 2 segundos y cada corrida duró 20 segundos. El Radar tuvo tres repeticiones por escalón. JDBC y módulos API tuvieron una repetición. Los resultados de latencia y throughput se obtuvieron únicamente de los archivos JTL.

| Prueba | N | Muestras | Errores | p95 peor, ms | p99 peor, ms | Muestras/s |
|---|---:|---:|---:|---:|---:|---:|
| JDBC | 2 | 122 | 0 | 11,00 | 7 432,57 | 6,15 |
| JDBC | 5 | 310 | 0 | 9,00 | 8 881,64 | 15,73 |
| 10 módulos API | 2 | 214 | 0 | 66,05 | 119,49 | 11,02 |
| 10 módulos API | 5 | 541 | 0 | 49,00 | 83,60 | 27,44 |
| Radar | 5 | 1 663 | 0 | 26,00 | 35,00 | 28,08 |
| Radar | 10 | 2 901 | 0 | 226,75 | 357,00 | 49,19 |
| Radar | 25 | 4 608 | 0 | 332,75 | 434,45 | 77,15 |

**25 usuarios concurrentes fue el mayor escalón evaluado con 0 % de errores.** Se observó el pico de 25 hilos en las tres repeticiones. No se observaron escalones inconformes hasta ese nivel. JDBC registró latencias iniciales largas, visibles en el p99. Las pruebas negativas de autenticación y RBAC se ejecutaron en Pytest.

Los JTL, logs, CSV, JSON e informes claros se guardaron localmente en `jmeter/evidencias/jdbc_20261201_105604/`, `modulos_20261201_105701/` y `radar_20261201_105756/`. El Reporte resumen nativo en tema Metal se capturó tras cargar `N25_R2.jtl`. [Captura real de JMeter](evidence/jmeter-n25-r2.png)

## Publicación

La carpeta recibida carecía de historial Git. Se creó `ErDavidGS/cyberrisk-intelligence` con autorización y se verificó el acceso público al contenido. El workflow queda en un commit local listo para enviar al completar el permiso OAuth. Los servicios web externos todavía carecen de URL verificada. [Despliegue](DEPLOYMENT.md) · [Repositorio público](https://github.com/ErDavidGS/cyberrisk-intelligence)
