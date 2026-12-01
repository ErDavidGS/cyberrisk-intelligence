from datetime import datetime
from fastapi import APIRouter,Depends,HTTPException,Request,Response
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import authorize,has_permission
from app.models.entities import GeneratedReport
from app.schemas.inputs import ReportInput
from app.reports.generator import snapshot,generate
from app.audit.events import log_event

router=APIRouter(prefix='/api/v1/reports',tags=['reports'])
@router.post('/generate')
def generate_report(body:ReportInput,request:Request,db:Session=Depends(get_db),user=Depends(authorize('reports:export'))):
    if body.kind=='audit' and not has_permission(db,user,'audit:export'):
        raise HTTPException(403,'Audit export requires audit:export permission')
    try:
        for v in (body.date_from,body.date_to):
            if v:datetime.fromisoformat(v)
        data=snapshot(db,body.kind,user.email,body.date_from,body.date_to,body.language)
        content=generate(data,body.format)
    except (ValueError,OverflowError) as exc:raise HTTPException(422,'Invalid report period') from exc
    db.add(GeneratedReport(user_id=user.id,kind=body.kind,format=body.format,filters=body.model_dump()))
    log_event(db,request,'reports','export',body.kind,details={'format':body.format,'rows':len(data['rows'])})
    db.commit()
    media={'pdf':'application/pdf','docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
           'xlsx':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}[body.format]
    return Response(content=content,media_type=media,headers={'Content-Disposition':f'attachment; filename="cyberrisk_{body.kind}.{body.format}"'})
