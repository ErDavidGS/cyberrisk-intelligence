# Instalación paso a paso en Windows 10/11

## 1. Herramientas

Instala Python 3.11 en `PATH`, Node.js 22 o superior y PostgreSQL. La entrega se probó con PostgreSQL 18.3. Verifica en PowerShell.

```powershell
python --version
node --version
npm --version
psql --version
```

## 2. PostgreSQL

Abre `psql -U postgres`. Sustituye la contraseña de ejemplo por un valor fuerte tuyo (no la escribas dentro de un repositorio Git):

```sql
CREATE ROLE cyberrisk LOGIN PASSWORD 'TU_PASSWORD_SEGURO';
CREATE DATABASE cyberrisk OWNER cyberrisk ENCODING 'UTF8';
```

El instalador pide por separado host, puerto, base, usuario y la contraseña oculta, y genera internamente una URL segura. No escribas contraseñas en líneas de comandos visibles. La configuración de PostgreSQL debe aceptar localhost.

## 3. Instalación del sistema

Descomprime el ZIP y abre PowerShell en la carpeta `cyberrisk-intelligence`:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\setup_windows.ps1
```

El script crea el entorno virtual y, **solo si todavía no existe `backend/.env`**, genera JWT_SECRET, AUTOMATION_KEY y una contraseña inicial aleatoria. Corregimos el conflicto de PowerShell con su variable automática `$PWD`. **Si ya tienes el sistema instalado, conserva tu `.env`, datos y contraseña; no se reinicia la base**. No requiere Linux/Docker. Si npm falla, comprueba la conexión a Internet; el frontend no está compilado dentro del ZIP.

## 4. Ejecutar la plataforma

Inicia las tres aplicaciones desde la raíz.

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\start_all.ps1
powershell -ExecutionPolicy Bypass -File .\tools\verify_all.ps1
```

Entradas locales en `http://127.0.0.1:5173`, Swagger en `http://127.0.0.1:8000/docs` y Streamlit en `http://127.0.0.1:8501`. Usa la cuenta inicial. El script muestra el proceso que ocupa un puerto y acepta `-FrontendPort`, `-BackendPort` y `-StreamlitPort`. Ejecuta `stop_all.ps1` para detener los procesos de esta instalación.

### Recuperar una cuenta administrativa existente

Si la contraseña vigente no está disponible y el correo de recuperación está deshabilitado, un operador con acceso autorizado a PostgreSQL local puede recuperar la cuenta desde PowerShell interactivo.

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m scripts.recover_admin
Pop-Location
```

Introduce el correo de la cuenta activa y escribe dos veces una contraseña nueva en el campo oculto. Escribe `RECUPERAR` para confirmar. El comando conserva el identificador, el rol, los datos y `backend/.env`, cierra las sesiones de esa cuenta y registra la operación en la bitácora. La recuperación puede cancelarse antes de confirmar.

## 5. Agentes locales y workflows (opcionales)

- Instala Ollama para Windows, inicia `ollama serve` (o la aplicación de escritorio Ollama) y ejecuta `ollama pull llama3.2:3b`.
- `backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-ai.txt` agrega LangChain y proveedor Ollama.
- Para LangFlow, crea otro entorno virtual Python compatible y `pip install langflow`; luego `langflow run --host 127.0.0.1 --port 7860`. Configura `LANGFLOW_FLOW_ID` en `backend\.env` después de crear/importar el flujo.
- Para n8n: Node instalado, `npm install -g n8n`; `n8n start`. Importa los JSON de `n8n/`, configura variables de entorno `CYBERRISK_API_URL`/`CYBERRISK_AUTOMATION_KEY`. La contraseña del servidor no se comparte con workflows.

La correlación KEV/EPSS y CyberRisk Assistant funcionan con PostgreSQL sin modelos instalados. Las pantallas específicas de Ollama y LangFlow requieren sus respectivos servicios.

## 6. Verificación

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```

Prueba inventario, asociación CVE, Radar, reportes y auditoría desde la UI. La consulta a CISA puede requerir salida HTTPS libre a `www.cisa.gov`, y FIRST a `api.first.org`. No atribuyas resultados reales hasta que `sync_runs` indique `success` con fuente y fecha.

## 7. Solución de problemas

- `psycopg.OperationalError`: confirmar credenciales, puerto 5432 y creación de BD.
- `relation does not exist`: ejecutar `cd backend; alembic upgrade head` usando el Python del entorno.
- `JWT_SECRET...`: revisar `backend/.env` y secreto aleatorio no placeholder.
- `npm ... EAI_AGAIN`: comprobar DNS/proxy y `registry.npmjs.org`.
- `503 Ollama unavailable`: instalar `requirements-ai.txt`, iniciar Ollama y descargar el modelo.
- `503 LangFlow`: importar flujo y configurar el ID correcto.
- `502 sync`: consultar `/api/v1/resources/sync_runs`, verificar conectividad oficial, reintentar.
- `429`: limitación de intentos de login/recuperación; esperar ventana de seguridad.

## 8. Seguridad antes de producción

Usa HTTPS detrás de proxy, cookies Secure, secretos únicos, SMTP seguro, backups automatizados, usuarios con mínimos privilegios, monitoreo de logs, antivirus de dependencias, rate limiting persistente y pruebas de carga. No expongas Ollama/n8n/LangFlow a Internet sin autenticación. La base por defecto se conecta a localhost, no a Internet.

## 9. Pruebas de carga obligatorias (JMeter)

Instala Java 17 o superior, por ejemplo desde `winget` o el sitio del distribuidor. Después desde la raíz:

```powershell
powershell -ExecutionPolicy Bypass -File .\jmeter\tools\instalar_jmeter.ps1
powershell -ExecutionPolicy Bypass -File .\jmeter\tools\ejecutar_escalones.ps1 -Tipo jdbc -Niveles "5,10,25,50" -Repeticiones 3
powershell -ExecutionPolicy Bypass -File .\jmeter\tools\ejecutar_escalones.ps1 -Tipo modulos -Niveles "5,10,25,50" -Repeticiones 3
powershell -ExecutionPolicy Bypass -File .\jmeter\tools\ejecutar_escalones.ps1 -Tipo radar -Niveles "5,10,25,50,100,150,200,250,300,350,400,500" -Repeticiones 3
powershell -ExecutionPolicy Bypass -File .\jmeter\tools\abrir_jmeter_claro.ps1 -Tipo radar
```

El último comando abre JMeter en tema claro para cargar los archivos JTL generados y obtener capturas reales. Toda la evidencia, incluidos **los N intermedios**, se describe en `jmeter/GUIA_JMETER.md`.
