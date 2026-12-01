"""Rule-based, transparent and idempotent exploit-priority radar."""
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, func, text
from sqlalchemy.orm import Session
from app.models.entities import (Asset, Vulnerability, AssetVulnerability, KevEntry, EpssScore,
                                 RiskEvaluation, Alert, Ticket, Notification, SyncRun)
from app.integrations.sources import get_kev, get_epss
from app.risk import evaluate


def latest_epss_subq(db: Session, cve: str):
    return db.scalar(select(EpssScore).where(EpssScore.cve_id == cve).order_by(EpssScore.score_date.desc(), EpssScore.id.desc()).limit(1))


def radar_rows(db: Session, limit: int = 1000, *, cve_id: str | None = None, asset_id: int | None = None):
    """Retrieve the latest KEV/EPSS data in bounded batches rather than per-row DB calls.

    This endpoint is exercised by the N-users JMeter campaign. Never cache a
    synthetic catalog or make live CISA/FIRST calls from this read-only view.
    """
    statement = (
        select(AssetVulnerability, Asset, Vulnerability)
        .join(Asset, Asset.id == AssetVulnerability.asset_id)
        .join(Vulnerability, Vulnerability.id == AssetVulnerability.vulnerability_id)
    )
    if cve_id:
        statement = statement.where(Vulnerability.cve_id == cve_id)
    if asset_id:
        statement = statement.where(Asset.id == asset_id)
    rows = db.execute(statement.order_by(AssetVulnerability.id).limit(limit)).all()
    if not rows:
        return []

    cves = sorted({vul.cve_id for _, _, vul in rows})
    kev_ids = set()
    epss_latest = {}
    # Batching also respects SQLite test environments with conservative
    # parameter limits, while remaining efficient on PostgreSQL.
    for i in range(0, len(cves), 400):
        group = cves[i:i + 400]
        kev_ids.update(db.scalars(
            select(KevEntry.cve_id).where(
                KevEntry.active == True, KevEntry.cve_id.in_(group)
            )
        ).all())
        entries = db.scalars(
            select(EpssScore)
            .where(EpssScore.cve_id.in_(group))
            .order_by(EpssScore.cve_id, EpssScore.score_date.desc(), EpssScore.id.desc())
        ).all()
        for record in entries:
            epss_latest.setdefault(record.cve_id, record)

    output = []
    for relation, asset, vul in rows:
        active_kev = vul.cve_id in kev_ids
        ep = epss_latest.get(vul.cve_id)
        score, priority, why = evaluate(active_kev, ep.epss if ep else None, vul.cvss, asset.criticality)
        output.append({
            'asset_id': asset.id, 'asset': asset.name,
            'criticality': asset.criticality, 'cve_id': vul.cve_id,
            'cvss': vul.cvss, 'kev': active_kev,
            'epss': ep.epss if ep else None,
            'epss_date': ep.score_date if ep else None,
            'risk_score': score, 'priority': priority,
            'status': relation.status,
            'detected_at': relation.detected_at.isoformat() if relation.detected_at else None,
            'reason': why,
        })
    output.sort(key=lambda row: row['risk_score'], reverse=True)
    return output


def sync_sources(db: Session) -> dict:
    """Fetch all external data first, then perform one consistent DB transaction."""
    run=SyncRun(status='running')
    db.add(run); db.commit(); db.refresh(run)
    try:
        if db.bind.dialect.name == 'postgresql':
            locked = db.scalar(text('select pg_try_advisory_xact_lock(808, hashtext(current_schema()))'))
            if not locked:
                raise RuntimeError('Another source synchronization is already in progress')
        kev_data=get_kev()
        cves=list(db.scalars(select(Vulnerability.cve_id).join(AssetVulnerability,AssetVulnerability.vulnerability_id==Vulnerability.id).distinct()))
        epss_data=get_epss(cves)
        seen=set()
        for record in kev_data['entries']:
            cve=record['cveID'].upper(); seen.add(cve)
            k=db.scalar(select(KevEntry).where(KevEntry.cve_id==cve))
            if not k:
                k=KevEntry(cve_id=cve); db.add(k)
            k.vendor=str(record.get('vendorProject') or '')[:180]
            k.product=str(record.get('product') or '')[:180]
            k.name=str(record.get('vulnerabilityName') or '')[:350]
            k.date_added=str(record.get('dateAdded') or '')[:10]
            k.due_date=str(record.get('dueDate') or '')[:10]
            k.description=str(record.get('shortDescription') or '')
            k.required_action=str(record.get('requiredAction') or '')
            k.ransomware_use=str(record.get('knownRansomwareCampaignUse') or 'Unknown')[:32]
            k.source_version=kev_data['version']; k.active=True; k.fetched_at=datetime.now(timezone.utc)
        # Entries absent from the new complete feed are marked inactive (not silently retained as current).
        for old in db.scalars(select(KevEntry).where(KevEntry.active==True)):
            if old.cve_id not in seen: old.active=False
        for cve,data in epss_data.items():
            day=data['date']
            if not day: raise ValueError('Missing EPSS score date')
            rec=db.scalar(select(EpssScore).where(EpssScore.cve_id==cve,EpssScore.score_date==day))
            if not rec:
                rec=EpssScore(cve_id=cve,score_date=day,epss=data['epss'],percentile=data['percentile']);db.add(rec)
            else:
                rec.epss=data['epss'];rec.percentile=data['percentile']
        db.flush()
        new_alerts=0;new_tickets=0; evaluated=0
        for av,asset,vul in db.execute(select(AssetVulnerability,Asset,Vulnerability).join(Asset,Asset.id==AssetVulnerability.asset_id).join(Vulnerability,Vulnerability.id==AssetVulnerability.vulnerability_id).where(AssetVulnerability.status!='resolved')).all():
            kev=vul.cve_id in seen
            ep=epss_data.get(vul.cve_id)
            historical = latest_epss_subq(db, vul.cve_id) if ep is None else None
            ep_value = ep['epss'] if ep is not None else historical.epss if historical else None
            score,priority,reason=evaluate(kev,ep_value,vul.cvss,asset.criticality)
            last=db.scalar(select(RiskEvaluation).where(RiskEvaluation.asset_id==asset.id,RiskEvaluation.vulnerability_id==vul.id).order_by(RiskEvaluation.id.desc()).limit(1))
            if not last or last.score != score or last.priority != priority or last.kev != kev:
                db.add(RiskEvaluation(asset_id=asset.id,vulnerability_id=vul.id,score=score,priority=priority,kev=kev,epss=ep_value,reasoning=reason))
            evaluated+=1
            if kev or (ep_value is not None and ep_value>=0.5):
                key=f'{"KEV" if kev else "EPSS"}:{asset.id}:{vul.cve_id}'
                alert=db.scalar(select(Alert).where(Alert.dedup_key==key))
                if not alert:
                    alert=Alert(dedup_key=key,asset_id=asset.id,cve_id=vul.cve_id,title=f'{vul.cve_id} affecting {asset.name}',
                                severity='critical' if kev else priority,details=reason)
                    db.add(alert);db.flush();new_alerts+=1
                    db.add(Notification(title=f'New {"KEV" if kev else "EPSS"} exposure',message=f'{asset.name}: {vul.cve_id}'))
                ticket=db.scalar(select(Ticket).where(Ticket.dedup_key==key))
                if not ticket:
                    db.add(Ticket(dedup_key=key,alert_id=alert.id,title=f'Remediate {vul.cve_id} on {asset.name}',priority=priority,
                                  remediation='Review vendor remediation and validate patch or compensating controls.',
                                  due_at=datetime.now(timezone.utc)+timedelta(days=2 if kev else 7)))
                    new_tickets+=1
        run.status='success';run.finished_at=datetime.now(timezone.utc);run.kev_version=kev_data['version']
        run.kev_count=len(seen);run.epss_count=len(epss_data);run.alerts_created=new_alerts;run.tickets_created=new_tickets
        db.commit()
        return {'run_id':run.id,'status':run.status,'kev_source':kev_data['source_url'],'kev_version':kev_data['version'],'kev_count':len(seen),'epss_count':len(epss_data),'evaluated':evaluated,'alerts_created':new_alerts,'tickets_created':new_tickets}
    except Exception as exc:
        db.rollback()
        run=db.get(SyncRun,run.id)
        run.status='failed';run.finished_at=datetime.now(timezone.utc);run.error=str(exc)[:1500]
        db.commit()
        raise


def dashboard(db: Session) -> dict:
    def count(model):return db.scalar(select(func.count()).select_from(model)) or 0
    kev_ids=set(db.scalars(select(KevEntry.cve_id).where(KevEntry.active==True)))
    affected=db.scalar(select(func.count(func.distinct(AssetVulnerability.asset_id)))) or 0
    from app.models.entities import Incident
    overdue=db.scalar(select(func.count()).select_from(Ticket).where(Ticket.status!='resolved', Ticket.due_at < datetime.now(timezone.utc))) or 0
    resolved=db.scalars(select(Ticket).where(Ticket.resolved_at.is_not(None))).all()
    remediation_hours=round(sum((t.resolved_at.replace(tzinfo=timezone.utc) if t.resolved_at.tzinfo is None else t.resolved_at).timestamp()-(t.created_at.replace(tzinfo=timezone.utc) if t.created_at.tzinfo is None else t.created_at).timestamp() for t in resolved)/3600/len(resolved),1) if resolved else None
    return {'tickets_overdue':overdue,'mean_remediation_hours':remediation_hours,'incidents_open':db.scalar(select(func.count()).select_from(Incident).where(Incident.status!='closed')) or 0,'assets':count(Asset),'assets_affected':affected,'vulnerabilities':count(Vulnerability),'asset_vulnerabilities':count(AssetVulnerability),
            'kev_relevant':db.scalar(select(func.count()).select_from(Vulnerability).where(Vulnerability.cve_id.in_(kev_ids))) if kev_ids else 0,
            'alerts_open':db.scalar(select(func.count()).select_from(Alert).where(Alert.status=='open')) or 0,
            'tickets_open':db.scalar(select(func.count()).select_from(Ticket).where(Ticket.status=='open')) or 0,
            'last_sync':None}
