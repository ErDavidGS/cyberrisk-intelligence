import hmac
import httpx
from datetime import datetime,timezone
from fastapi import APIRouter,Depends,HTTPException,Request,Header
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core import config
from app.core.security import authorize,current_user,has_permission,rate_limit
from app.models import entities as m
from app.audit.events import log_event
from app.services.radar import sync_sources
from app.ai.assistant import contextual_answer,build_authorized_context
from app.ai.chat import answer_chat
from app.schemas.inputs import AskInput,ChatInput,RunFlowInput

router=APIRouter(prefix='/api/v1',tags=['integrations-and-ai'])

@router.post('/integrations/daily-sync')
def daily_sync(request:Request,x_automation_key:str|None=Header(default=None),db:Session=Depends(get_db)):
    if not config.AUTOMATION_KEY or not x_automation_key or not hmac.compare_digest(config.AUTOMATION_KEY,x_automation_key):
        raise HTTPException(403,'Automation key invalid')
    run=m.AutomationRun(workflow='daily-kev-epss',status='running');db.add(run);db.commit();db.refresh(run)
    try:
        result=sync_sources(db)
        run=db.get(m.AutomationRun,run.id);run.status='success';run.result=result;run.finished_at=datetime.now(timezone.utc)
        log_event(db,request,'automation','daily-sync',str(run.id),details={'result':'success'})
        db.commit();return result
    except Exception as exc:
        db.rollback();run=db.get(m.AutomationRun,run.id);run.status='failed';run.result={'error':type(exc).__name__};run.finished_at=datetime.now(timezone.utc)
        log_event(db,request,'automation','daily-sync',str(run.id),'error');db.commit()
        raise HTTPException(502,'Source sync failed; inspect sync_runs') from exc

@router.post('/automation/execute')
def execute_workflow(request:Request,db:Session=Depends(get_db),user=Depends(authorize('automation:create'))):
    run=m.AutomationRun(workflow='on-demand-correlation',status='running');db.add(run);db.commit();db.refresh(run)
    try:
        result=sync_sources(db)
        run=db.get(m.AutomationRun,run.id);run.status='success';run.result=result;run.finished_at=datetime.now(timezone.utc)
        log_event(db,request,'automation','execute',str(run.id));db.commit()
        return {'workflow_run_id':run.id,**result}
    except Exception as exc:
        db.rollback();run=db.get(m.AutomationRun,run.id);run.status='failed';run.result={'error':type(exc).__name__};run.finished_at=datetime.now(timezone.utc)
        log_event(db,request,'automation','execute',str(run.id),'error');db.commit()
        raise HTTPException(502,'Synchronization failed') from exc

@router.get('/integrations/health')
def health(db:Session=Depends(get_db),user=Depends(authorize('settings:read'))):
    endpoints={'ollama':config.OLLAMA_URL.rstrip('/')+'/api/tags','langflow':config.LANGFLOW_URL.rstrip('/')+'/health','n8n':config.N8N_URL.rstrip('/')+'/healthz'}
    out={}
    with httpx.Client(timeout=2) as client:
        for name,url in endpoints.items():
            try:r=client.get(url);out[name]={'available':r.status_code==200,'http_status':r.status_code}
            except httpx.RequestError:out[name]={'available':False,'http_status':None}
    out['langflow_flow_configured']=bool(config.LANGFLOW_FLOW_ID)
    return out

@router.post('/ai/ask')
def ask_ai(body:AskInput,request:Request,db:Session=Depends(get_db),user=Depends(authorize('ai:create'))):
    if not all(has_permission(db, user, permission) for permission in ('radar:read', 'dashboard:read')):
        raise HTTPException(403, 'AI context requires radar and dashboard access')
    rate_limit(f'chat:{user.id}', 12, 60)
    try:answer=contextual_answer(db,body.question)
    except Exception as exc:
        raise HTTPException(503,'LangChain/Ollama is not available; core radar remains functional') from exc
    db.add(m.AIExecution(user_id=user.id,provider='langchain+ollama',prompt=body.question,response=answer['answer']))
    log_event(db,request,'ai','ask','langchain');db.commit();return answer

@router.post('/ai/chat')
def chat(body: ChatInput, request: Request, db: Session = Depends(get_db), user=Depends(authorize('ai:create'))):
    rate_limit(f'chat:{user.id}', 12, 60)
    question = body.question.strip()
    if len(question) < 3:
        raise HTTPException(422, 'Question must contain at least three characters')
    result = answer_chat(db, user, question, body.language)
    log_event(db, request, 'ai', 'chat', result['provider'],
              details={'channel': body.channel, 'language': body.language, 'mode': result['mode']})
    db.commit()
    return result

@router.post('/ai/langflow/run')
def run_flow(body:RunFlowInput,request:Request,db:Session=Depends(get_db),user=Depends(authorize('ai:create'))):
    if not all(has_permission(db, user, permission) for permission in ('radar:read', 'dashboard:read')):
        raise HTTPException(403, 'AI context requires radar and dashboard access')
    rate_limit(f'chat:{user.id}', 12, 60)
    if not config.LANGFLOW_FLOW_ID:
        raise HTTPException(503,'LANGFLOW_FLOW_ID is not configured; import the flow and set its ID')
    headers={'Content-Type':'application/json'}
    if config.LANGFLOW_API_KEY:headers['x-api-key']=config.LANGFLOW_API_KEY
    context=build_authorized_context(db)
    safe_input=('You are a defensive cybersecurity analyst. Only use the authorized factual context below; do not invent CVE identifiers, CVSS/EPSS scores, active exploitation evidence, or test results. Distinguish KEV from EPSS. If unknown, respond that the information is unavailable.\n'
                +'Authorized context: '+context+'\nUser request: '+body.question)
    try:
        with httpx.Client(timeout=45) as client:
            resp=client.post(f'{config.LANGFLOW_URL.rstrip("/")}/api/v1/run/{config.LANGFLOW_FLOW_ID}',headers=headers,
                             json={'input_value':safe_input,'input_type':'chat','output_type':'chat'})
            resp.raise_for_status();result=resp.json()
    except (httpx.HTTPError,ValueError) as exc:
        raise HTTPException(503,'LangFlow execution unavailable; check service and flow') from exc
    db.add(m.AIExecution(user_id=user.id,provider='langflow',prompt=body.question,response=str(result)[:20000]))
    log_event(db,request,'ai','flow-run',config.LANGFLOW_FLOW_ID);db.commit()
    return {'provider':'langflow','result':result,'execution':'remote'}

@router.post('/integrations/scheduled-report')
def scheduled_report(request:Request,x_automation_key:str|None=Header(default=None),db:Session=Depends(get_db)):
    """n8n service endpoint for an on-disk scheduled executive report."""
    if not config.AUTOMATION_KEY or not x_automation_key or not hmac.compare_digest(config.AUTOMATION_KEY,x_automation_key):
        raise HTTPException(403,'Automation key invalid')
    from sqlalchemy import select
    from pathlib import Path
    from app.reports.generator import snapshot,generate
    admin=db.scalar(select(m.User).join(m.Role,m.Role.id==m.User.role_id).where(m.Role.name=='superadmin',m.User.active==True).limit(1))
    if not admin:raise HTTPException(503,'Create an administrator account before scheduling reports')
    data=snapshot(db,'management',admin.email)
    output=Path(__file__).resolve().parents[2]/'exports'
    output.mkdir(mode=0o700,parents=True,exist_ok=True)
    filename=f'cyberrisk-management-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.pdf'
    target=output/filename
    target.write_bytes(generate(data,'pdf'))
    db.add(m.GeneratedReport(user_id=admin.id,kind='management',format='pdf',filters={'schedule':'n8n','file':filename}))
    log_event(db,request,'reports','scheduled-export',filename,details={'rows':len(data['rows'])})
    db.commit()
    return {'created':True,'filename':filename,'records':len(data['rows']),'stored_in':'backend/exports'}
