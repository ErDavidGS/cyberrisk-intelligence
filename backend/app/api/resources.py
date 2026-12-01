"""Server-side authorized inventory and operations CRUD."""
import csv
import io
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Query, UploadFile, File, Response
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import current_user, has_permission, validate_cve
from app.models import entities as m
from app.audit.events import log_event
from app.schemas.inputs import AssetInput, VulnerabilityInput, AssetVulnerabilityInput, NavigationInput

router = APIRouter(prefix='/api/v1', tags=['resources'])
RESOURCE_MODELS = {
    'assets':m.Asset,'vulnerabilities':m.Vulnerability,'asset_vulnerabilities':m.AssetVulnerability,
    'alerts':m.Alert,'incidents':m.Incident,'tickets':m.Ticket,'notifications':m.Notification,
    'sync_runs':m.SyncRun,'automation_runs':m.AutomationRun,'risk_evaluations':m.RiskEvaluation,
    'kev_entries':m.KevEntry,'epss_scores':m.EpssScore,'settings':m.SystemSetting,
}
WRITABLE = {'assets','vulnerabilities','asset_vulnerabilities','incidents','tickets','alerts','notifications','settings'}
DELETABLE = {'assets','vulnerabilities','asset_vulnerabilities','notifications'}
READ_ONLY_FIELDS={'id','created_at','detected_at','fetched_at','evaluated_at','started_at','finished_at','closed_at','resolved_at'}
IMMUTABLE={'cve_id','dedup_key','asset_id','vulnerability_id','key'}


def safe_csv_cell(value):
    if isinstance(value, str) and (value.startswith(('\t', '\r', '\n')) or value.lstrip().startswith(('=', '+', '-', '@'))):
        return "'" + value
    return value
ALLOWED_FIELDS = {
 'assets':{'name','hostname','ip_address','asset_type','owner','environment','criticality','status'},
 'vulnerabilities':{'cve_id','title','description','cvss','severity'},
 'asset_vulnerabilities':{'asset_id','vulnerability_id','status','notes'},
 'incidents':{'title','description','status','severity','owner','evidence'},
 'tickets':{'title','status','priority','assignee','remediation','due_at'},
 'alerts':{'title','status','severity','details','asset_id','cve_id'},
 'notifications':{'title','message','read','user_id'},
 'settings':{'key','value','description'},
}


def serialize(record):
    return jsonable_encoder({c.name:getattr(record,c.name) for c in record.__table__.columns})


def permission(db,user,resource,action):
    if not has_permission(db,user,f'{resource}:{action}'):
        raise HTTPException(403,f'Missing {resource}:{action} permission')


def validate_fields(resource, body, updating=False):
    if not body or set(body) - ALLOWED_FIELDS[resource]:
        raise HTTPException(422,'Invalid or missing fields')
    if updating and set(body) & IMMUTABLE:
        raise HTTPException(422,'Immutable association or reference field')
    if resource=='assets' and 'criticality' in body and (type(body['criticality'])!=int or not 1<=body['criticality']<=5):
        raise HTTPException(422,'criticality must be integer 1..5')
    if resource=='vulnerabilities':
        if 'cve_id' in body:body['cve_id']=validate_cve(body['cve_id'])
        if 'cvss' in body and body['cvss'] is not None and (not isinstance(body['cvss'],(float,int)) or not 0<=body['cvss']<=10):
            raise HTTPException(422,'CVSS must be in range 0..10')
    if resource=='alerts' and 'cve_id' in body and body['cve_id']:body['cve_id']=validate_cve(body['cve_id'])
    if resource=='tickets' and isinstance(body.get('due_at'),str):
        try:body['due_at']=datetime.fromisoformat(body['due_at'].replace('Z','+00:00'))
        except ValueError:raise HTTPException(422,'Invalid ISO date')
    for k,v in body.items():
        if isinstance(v,str) and len(v)>30000:raise HTTPException(422,f'{k} field too long')
    return body


@router.get('/resources/{resource}')
def list_resources(resource: str, request: Request, page: int=Query(1,ge=1), size: int=Query(25,ge=1,le=100), search: str='', status: str='', sort: str='id', order: str='desc', db: Session=Depends(get_db), user=Depends(current_user)):
    model=RESOURCE_MODELS.get(resource)
    if not model:raise HTTPException(404,'Unknown resource')
    permission(db,user,resource,'read')
    stmt=select(model)
    if search:
        cols=[getattr(model,col) for col in ('name','title','cve_id','hostname','message','key') if hasattr(model,col)]
        if cols:stmt=stmt.where(or_(*(col.ilike('%'+search[:150]+'%') for col in cols)))
    if status and hasattr(model,'status'):stmt=stmt.where(model.status==status)
    if sort not in ('id','created_at','started_at','name','cve_id','severity','status') or not hasattr(model,sort):sort='id'
    col=getattr(model,sort)
    stmt=stmt.order_by(col.desc() if order!='asc' else col.asc())
    count=db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    items=db.scalars(stmt.offset((page-1)*size).limit(size)).all()
    return {'items':[serialize(r) for r in items],'total':count,'page':page,'page_size':size}


@router.get('/resources/{resource}/{item_id}')
def get_resource(resource: str,item_id:int,db:Session=Depends(get_db),user=Depends(current_user)):
    model=RESOURCE_MODELS.get(resource)
    if not model:raise HTTPException(404,'Unknown resource')
    permission(db,user,resource,'read')
    record=db.get(model,item_id)
    if not record:raise HTTPException(404,'Record not found')
    return serialize(record)


@router.post('/resources/{resource}',status_code=201)
def create_resource(resource:str,body:dict,request:Request,db:Session=Depends(get_db),user=Depends(current_user)):
    if resource not in WRITABLE:raise HTTPException(404,'Resource is read-only')
    permission(db,user,resource,'create')
    body=validate_fields(resource,body.copy())
    if resource=='alerts':body['dedup_key']='MANUAL:'+__import__('secrets').token_hex(12)
    if resource=='settings' and body.get('key','').upper().find('SECRET')>=0:
        raise HTTPException(422,'Do not store secrets in settings; use environment variables')
    try:
        record=RESOURCE_MODELS[resource](**body)
        db.add(record);db.flush()
        log_event(db,request,resource,'create',str(record.id),details={'fields':list(body)})
        db.commit();return serialize(record)
    except IntegrityError as exc:
        db.rollback();raise HTTPException(409,'Duplicate or invalid reference') from exc


@router.patch('/resources/{resource}/{item_id}')
def update_resource(resource:str,item_id:int,body:dict,request:Request,db:Session=Depends(get_db),user=Depends(current_user)):
    if resource not in WRITABLE:raise HTTPException(404,'Resource is read-only')
    permission(db,user,resource,'update')
    rec=db.get(RESOURCE_MODELS[resource],item_id)
    if not rec:raise HTTPException(404,'Record not found')
    body=validate_fields(resource,body.copy(),True)
    for k,v in body.items():setattr(rec,k,v)
    if resource=='tickets' and body.get('status')=='resolved':rec.resolved_at=datetime.now(timezone.utc)
    if resource=='incidents' and body.get('status')=='closed':rec.closed_at=datetime.now(timezone.utc)
    log_event(db,request,resource,'update',str(item_id),details={'fields':list(body)})
    db.commit();return serialize(rec)


@router.delete('/resources/{resource}/{item_id}')
def delete_resource(resource:str,item_id:int,request:Request,db:Session=Depends(get_db),user=Depends(current_user)):
    if resource not in DELETABLE:raise HTTPException(405,'Deletion not allowed for this resource')
    permission(db,user,resource,'delete')
    rec=db.get(RESOURCE_MODELS[resource],item_id)
    if not rec:raise HTTPException(404,'Record not found')
    try:
        db.delete(rec);log_event(db,request,resource,'delete',str(item_id));db.commit()
    except IntegrityError as exc:
        db.rollback();raise HTTPException(409,'Referenced by another record: resolve dependencies first') from exc
    return {'ok':True}


@router.post('/navigation')
def navigation(body:NavigationInput,request:Request,db:Session=Depends(get_db),user=Depends(current_user)):
    log_event(db,request,body.module,'navigation_'+body.action,'frontend',details={'navigation_event':True})
    db.commit();return {'ok':True}


@router.get('/audit')
def audit_events(request:Request, user_id:int|None=None, module:str|None=None, action:str|None=None, outcome:str|None=None, ip:str|None=None, date_from:str|None=None, date_to:str|None=None, search:str=Query('',max_length=120), page:int=Query(1,ge=1),size:int=Query(30,ge=1,le=100),db:Session=Depends(get_db),user=Depends(current_user)):
    permission(db,user,'audit','read')
    stmt=select(m.AuditLog)
    if user_id is not None:stmt=stmt.where(m.AuditLog.user_id==user_id)
    if module:stmt=stmt.where(m.AuditLog.module==module)
    if action:stmt=stmt.where(m.AuditLog.action==action)
    if outcome:stmt=stmt.where(m.AuditLog.outcome==outcome)
    if ip:stmt=stmt.where(m.AuditLog.ip_address==ip)
    if search.strip():
        stmt=stmt.where(or_(*(column.icontains(search.strip(), autoescape=True) for column in (
            m.AuditLog.module,m.AuditLog.action,m.AuditLog.resource,m.AuditLog.correlation_id))))
    try:
        if date_from:stmt=stmt.where(m.AuditLog.created_at>=datetime.fromisoformat(date_from))
        if date_to:stmt=stmt.where(m.AuditLog.created_at<=datetime.fromisoformat(date_to))
    except ValueError:raise HTTPException(422,'Invalid date filter')
    count=db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows=db.scalars(stmt.order_by(m.AuditLog.id.desc()).offset((page-1)*size).limit(size))
    return {'items':[serialize(r) for r in rows],'total':count,'page':page,'page_size':size}


@router.post('/inventory/import-csv')
async def import_assets(request:Request,file:UploadFile=File(...),db:Session=Depends(get_db),user=Depends(current_user)):
    permission(db,user,'assets','create')
    data=await file.read(1_000_001)
    if len(data)>1_000_000:raise HTTPException(413,'CSV over 1 MB')
    try:
        rows=list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
        parsed=[AssetInput(**{**r,'criticality':int(r.get('criticality') or 3)}).model_dump() for r in rows]
    except (UnicodeDecodeError,ValueError,TypeError) as exc:
        raise HTTPException(422,'CSV schema invalid: name,hostname,ip_address,asset_type,owner,environment,criticality,status') from exc
    if len(parsed)>500:raise HTTPException(422,'Maximum 500 assets per import')
    for row in parsed:db.add(m.Asset(**row))
    log_event(db,request,'assets','import','csv',details={'records':len(parsed)})
    db.commit();return {'created':len(parsed)}


@router.get('/inventory/export-csv')
def export_assets(request:Request,db:Session=Depends(get_db),user=Depends(current_user)):
    permission(db,user,'assets','export')
    output=io.StringIO()
    keys=['id','name','hostname','ip_address','asset_type','owner','environment','criticality','status']
    w=csv.DictWriter(output,fieldnames=keys);w.writeheader()
    for a in db.scalars(select(m.Asset).order_by(m.Asset.id)):
        w.writerow({k:safe_csv_cell(getattr(a,k)) for k in keys})
    log_event(db,request,'assets','export','csv');db.commit()
    return Response(content='\ufeff'+output.getvalue(),media_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename="assets.csv"'})
