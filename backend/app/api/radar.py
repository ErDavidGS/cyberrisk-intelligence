from datetime import datetime, timezone
import csv
import io
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request, Query, Response
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.models import entities as m
from app.core.database import get_db
from app.core.security import authorize, current_user
from app.audit.events import log_event
from app.services.radar import radar_rows, dashboard, sync_sources
from app.api.resources import serialize, safe_csv_cell

router=APIRouter(prefix='/api/v1',tags=['radar-and-analytics'])

@router.get('/dashboard')
def get_dashboard(db:Session=Depends(get_db),user=Depends(authorize('dashboard:read'))):
    stats=dashboard(db)
    stats['incidents_open']=db.scalar(select(func.count()).select_from(m.Incident).where(m.Incident.status!='closed')) or 0
    last=db.scalar(select(m.SyncRun).order_by(m.SyncRun.id.desc()).limit(1))
    stats['last_sync']=serialize(last) if last else None
    data=radar_rows(db,1000)
    stats['priorities']={p:sum(x['priority']==p for x in data) for p in ['critical','high','medium','low']}
    stats['top_risks']=data[:8]
    stats['ticket_states']={p:db.scalar(select(func.count()).select_from(m.Ticket).where(m.Ticket.status==p)) or 0 for p in ['open','in_progress','resolved']}
    return stats

@router.get('/radar')
def get_radar(limit:int=250,db:Session=Depends(get_db),user=Depends(authorize('radar:read'))):
    return {'items':radar_rows(db,max(1,min(limit,1500))), 'kev_meaning':'known active exploitation','epss_meaning':'predicted exploitation probability in the next 30 days'}


@router.get('/science/findings')
def scientific_findings(
    request: Request, cve: str | None = Query(default=None, pattern=r'^CVE-\d{4}-\d{4,}$', max_length=32),
    asset_id: int | None = Query(default=None, ge=1), priority: Literal['critical', 'high', 'medium', 'low'] | None = None,
    format: Literal['json', 'csv'] = 'json', db: Session = Depends(get_db), user=Depends(authorize('radar:read')),
):
    rows = radar_rows(db, 1501, cve_id=cve, asset_id=asset_id)
    bounded = len(rows) > 1500
    rows = [row for row in rows[:1500] if priority is None or row['priority'] == priority]
    columns = ('cve_id', 'asset_id', 'asset', 'criticality', 'kev', 'epss', 'epss_date', 'cvss', 'risk_score', 'priority')
    results = [{key: row[key] for key in columns} for row in rows]
    latest = db.scalar(select(m.SyncRun).where(m.SyncRun.status == 'success').order_by(m.SyncRun.id.desc()).limit(1))
    provenance = {'source': 'organizational_inventory', 'kev_version': latest.kev_version if latest else None,
                  'synchronized_at': latest.finished_at if latest else None}
    log_event(db, request, 'science', 'export' if format == 'csv' else 'read', 'findings', details={'rows': len(results)})
    db.commit()
    if format == 'csv':
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=columns)
        writer.writeheader()
        for row in results:
            row['asset'] = safe_csv_cell(row['asset'])
            writer.writerow(row)
        return Response(output.getvalue(), media_type='text/csv', headers={'Cache-Control': 'no-store',
                        'Content-Disposition': 'attachment; filename="cyberrisk-findings.csv"'})
    return {'items': results, 'provenance': provenance, 'bounded': bounded}

@router.post('/radar/sync')
def run_sync(request:Request,db:Session=Depends(get_db),user=Depends(authorize('radar:create'))):
    try:
        result=sync_sources(db)
        log_event(db,request,'radar','sync',str(result['run_id']),details={'alerts_created':result['alerts_created'],'tickets_created':result['tickets_created']})
        db.commit();return result
    except Exception as exc:
        log_event(db,request,'radar','sync','sources','error',details={'error_type':type(exc).__name__},status_code=502)
        db.commit();raise HTTPException(502,'Source synchronization failed; check sync_runs history') from exc

@router.get('/risk/history')
def risk_history(asset_id:int|None=None,db:Session=Depends(get_db),user=Depends(authorize('risk:read'))):
    stmt=select(m.RiskEvaluation).order_by(m.RiskEvaluation.id.desc()).limit(500)
    if asset_id:stmt=select(m.RiskEvaluation).where(m.RiskEvaluation.asset_id==asset_id).order_by(m.RiskEvaluation.id.desc()).limit(500)
    return [serialize(x) for x in db.scalars(stmt)]


@router.get('/analytics/trends')
def risk_trends(days:int=30,db:Session=Depends(get_db),user=Depends(authorize('risk:read'))):
    """Pandas daily trends computed exclusively from persisted evaluation timestamps."""
    import pandas as pd
    from datetime import timedelta
    days=max(1,min(days,365))
    cutoff=datetime.now(timezone.utc)-timedelta(days=days)
    rows=db.scalars(select(m.RiskEvaluation).where(m.RiskEvaluation.evaluated_at>=cutoff).order_by(m.RiskEvaluation.evaluated_at.asc()).limit(50000)).all()
    if not rows:return {'data':[],'days':days,'source':'risk_evaluations'}
    df=pd.DataFrame([{'day':str(r.evaluated_at)[:10],'score':r.score} for r in rows])
    groups=df.groupby('day',as_index=False).agg(mean_score=('score','mean'),observations=('score','size'))
    return {'data':[{'day':r['day'],'mean_score':round(float(r['mean_score']),2),'observations':int(r['observations'])} for r in groups.to_dict(orient='records')], 'days':days,'source':'risk_evaluations'}
