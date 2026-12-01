# n8n integration

Import `01_Daily_CISA_KEV_FIRST_EPSS.json` and `02_Weekly_Executive_Report.json` using **Import from file**. The automation delegates HTTP acquisition, validation, relational correlation, idempotent alert/ticket creation and auditing to the FastAPI backend; n8n owns scheduling, retries, visibility and downstream integrations. Backend creates user notifications on new findings. This avoids maintaining two competing vulnerability processing engines.

Configure the n8n process environment variables `CYBERRISK_API_URL` (default `http://127.0.0.1:8000` for native Windows execution) and `CYBERRISK_AUTOMATION_KEY` (the same strong key as backend `.env`). Restart n8n and activate workflows. Never commit this key.

**No n8n runtime was available for import/execution verification in the authoring environment**; inspect node-version compatibility in your installed n8n release. For native Windows installs, use `npm install -g n8n` then `n8n start`. For container installs the backend address will differ. The production deployment should use TLS and a secrets manager.

Notes: FIRST EPSS API is a lookup service used against only asset-associated CVEs. CISA's complete KEV JSON is read daily. The backend tracks outcomes in `sync_runs`, `automation_runs`, and `audit_logs`; retries are idempotent by resource keys and `(CVE, date)` uniqueness.
