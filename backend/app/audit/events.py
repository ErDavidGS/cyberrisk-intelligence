from fastapi import Request
from sqlalchemy.orm import Session
from app.models.entities import AuditLog
from app.core.config import AUDIT_CLIENT_IP


def log_event(db: Session, request: Request | None, module: str, action: str, resource: str = '', outcome: str = 'ok', authorized: bool = True, details: dict | None = None, user=None, status_code: int | None = None):
    principal = user or (getattr(request.state, 'user', None) if request else None)
    if request is not None:
        if outcome != 'ok' and status_code is not None:
            request.state.audited_failure = True
        if status_code is None and outcome == 'ok':
            route = request.scope.get('route')
            status_code = getattr(route, 'status_code', None) or 200
    db.add(AuditLog(user_id=principal.id if principal else None, role=principal.role.name if principal else None,
                    session_id=getattr(request.state, 'session_id', None) if request else None,
                    ip_address=request.client.host if AUDIT_CLIENT_IP and request and request.client else None,
                    http_method=request.method if request else None, status_code=status_code,
                    correlation_id=getattr(request.state, 'correlation_id', None) if request else None,
                    module=module[:80], action=action[:80], resource=str(resource)[:256],
                    outcome=outcome, authorized=authorized, details=details or {}))
