"""CyberRisk Intelligence API. Start: uvicorn app.main:app --reload"""
import logging
import time
from uuid import uuid4
from contextlib import asynccontextmanager
from fastapi import FastAPI,Request,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.concurrency import run_in_threadpool
from app.core import config
from app.core.database import SessionLocal, engine
from app.audit.events import log_event
from app.api import auth,resources,radar,reports,integrations

logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(name)s %(message)s')
log=logging.getLogger('cyberrisk')

@asynccontextmanager
async def lifespan(app:FastAPI):
    config.validate_production()
    # No tables are silently created: run Alembic migrations before startup.
    yield

app=FastAPI(title='CyberRisk Intelligence API',description='CISA KEV + FIRST EPSS correlated with an authorized asset inventory',version='1.0.0',lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=config.CORS_ORIGINS,allow_credentials=True,allow_methods=['GET','POST','PATCH','DELETE','PUT'],allow_headers=['Authorization','Content-Type','X-Automation-Key'],expose_headers=['X-Request-ID'])


def audit_failure(request: Request, status: int) -> None:
    if getattr(request.state, 'audited_failure', False) or not request.url.path.startswith('/api/v1/'):
        return
    route = getattr(request.scope.get('route'), 'path', '')
    if not route or (route == '/api/v1/auth/refresh' and status == 401):
        return
    parts = route.split('/')
    module = parts[3]
    resource = request.path_params.get('resource')
    if module == 'resources' and resource in resources.RESOURCE_MODELS:
        module = resource
    try:
        with SessionLocal() as db:
            outcome = 'denied' if status in {401, 403} else 'error' if status >= 500 else 'warning'
            log_event(db, request, module, 'http_failure', route, outcome, status not in {401, 403}, status_code=status)
            db.commit()
    except Exception:
        log.error('Audit write failed request_id=%s', request.state.correlation_id)

@app.middleware('http')
async def request_metrics(request:Request,call_next):
    request.state.correlation_id = uuid4().hex
    started=time.monotonic()
    try:
        response = await call_next(request)
    except Exception:
        await run_in_threadpool(audit_failure, request, 500)
        raise
    if response.status_code >= 400:
        await run_in_threadpool(audit_failure, request, response.status_code)
    response.headers['X-Request-ID'] = request.state.correlation_id
    log.info('request method=%s route=%s status=%s request_id=%s duration_ms=%.1f', request.method,
             getattr(request.scope.get('route'), 'path', ''), response.status_code,
             request.state.correlation_id, (time.monotonic()-started)*1000)
    return response

@app.exception_handler(Exception)
async def unhandled(request:Request,exc:Exception):
    log.exception('Unhandled API error')
    return JSONResponse({'detail':'Internal server error'}, status_code=500,
                        headers={'X-Request-ID':request.state.correlation_id})

@app.get('/health',tags=['system'])
def health():
    try:
        with engine.connect() as connection:
            statement = 'SELECT version_num FROM alembic_version LIMIT 1' if engine.dialect.name == 'postgresql' else 'SELECT 1'
            if connection.scalar(text(statement)) is None:
                raise RuntimeError('No database migration recorded')
    except Exception as exc:
        raise HTTPException(503, 'Database unavailable or migrations required') from exc
    return {'status':'ok','service':'cyberrisk-api','version':'1.0.0'}

for router in [auth.router,auth.users_router,resources.router,radar.router,reports.router,integrations.router]:
    app.include_router(router)
