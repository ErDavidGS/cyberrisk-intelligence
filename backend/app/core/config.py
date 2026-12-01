"""Environment configuration; production secrets are never bundled."""
import os
from sqlalchemy.engine import make_url
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / '.env', override=False)
load_dotenv(PROJECT_ROOT / 'backend' / '.env', override=False)
load_dotenv(Path(__file__).resolve().parents[2] / '.env', override=False)

DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql+psycopg://cyberrisk:cyberrisk@localhost:5432/cyberrisk')
if DATABASE_URL.startswith(('postgres://', 'postgresql://')):
    DATABASE_URL = 'postgresql+psycopg://' + DATABASE_URL.split('://', 1)[1]
JWT_SECRET = os.getenv('JWT_SECRET', '')
APP_ENV = os.getenv('APP_ENV', 'development')
CORS_ORIGINS = [s.strip() for s in os.getenv('CORS_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173').split(',') if s.strip()]
if APP_ENV == 'development' and os.getenv('CYBERRISK_LOCAL_FRONTEND_ORIGIN', '').startswith('http://127.0.0.1:'):
    CORS_ORIGINS.append(os.environ['CYBERRISK_LOCAL_FRONTEND_ORIGIN'])
JWT_EXP_MINUTES = int(os.getenv('JWT_EXP_MINUTES', '30'))
REFRESH_EXP_DAYS = int(os.getenv('REFRESH_EXP_DAYS', '7'))
KEV_URL = 'https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json'
KEV_MIRROR_URL = 'https://raw.githubusercontent.com/cisagov/kev-data/develop/known_exploited_vulnerabilities.json'
EPSS_URL = 'https://api.first.org/data/v1/epss'
AUTOMATION_KEY = os.getenv('AUTOMATION_KEY', '')
OLLAMA_URL = os.getenv('OLLAMA_URL', 'http://localhost:11434')
OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'llama3.2:3b')
ASSISTANT_PROVIDER = os.getenv('ASSISTANT_PROVIDER', 'deterministic')
ASSISTANT_REMOTE_URL = os.getenv('ASSISTANT_REMOTE_URL', '')
ASSISTANT_REMOTE_KEY = os.getenv('ASSISTANT_REMOTE_KEY', '')
ASSISTANT_REMOTE_MODEL = os.getenv('ASSISTANT_REMOTE_MODEL', '')
AUDIT_CLIENT_IP = os.getenv('AUDIT_CLIENT_IP', 'false').lower() == 'true'
LANGFLOW_URL = os.getenv('LANGFLOW_URL', 'http://localhost:7860')
LANGFLOW_FLOW_ID = os.getenv('LANGFLOW_FLOW_ID', '')
LANGFLOW_API_KEY = os.getenv('LANGFLOW_API_KEY', '')
N8N_URL = os.getenv('N8N_URL', 'http://localhost:5678')
N8N_WEBHOOK_URL = os.getenv('N8N_WEBHOOK_URL', '')
SMTP_HOST = os.getenv('SMTP_HOST', '')
SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
SMTP_USER = os.getenv('SMTP_USER', '')
SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '')
SMTP_FROM = os.getenv('SMTP_FROM', '')
FRONTEND_URL = os.getenv('FRONTEND_URL', 'http://localhost:5173')


def validate_production() -> None:
    if APP_ENV == 'production':
        if len(JWT_SECRET) < 32 or JWT_SECRET.startswith('REPLACE'):
            raise RuntimeError('Configure JWT_SECRET with at least 32 random characters')
        if not AUTOMATION_KEY or len(AUTOMATION_KEY) < 24:
            raise RuntimeError('Configure a strong AUTOMATION_KEY')
        if not CORS_ORIGINS or any(not origin.startswith('https://') or '*' in origin for origin in CORS_ORIGINS):
            raise RuntimeError('Production CORS requires specific HTTPS origins')
        url = make_url(DATABASE_URL)
        if url.get_backend_name() != 'postgresql':
            raise RuntimeError('Production requires PostgreSQL')
        if url.host not in {'db', 'localhost', '127.0.0.1'} and url.query.get('sslmode') not in {'require', 'verify-ca', 'verify-full'}:
            raise RuntimeError('Remote PostgreSQL requires TLS via sslmode')
