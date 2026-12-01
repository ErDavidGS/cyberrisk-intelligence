import base64
import hashlib
import hmac
import re
import secrets
import time
from datetime import timedelta, timezone, datetime
from collections import defaultdict, deque
from threading import Lock
import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession
from app.core import config
from app.core.database import get_db
from app.models.entities import User, Session, Permission, RolePermission

_ITERATIONS = 390_000
CVE_PATTERN = re.compile(r'^CVE-\d{4}-\d{4,}$')
_FAILURES: dict[str, deque] = defaultdict(deque)
_RATE_LOCK = Lock()
_NEXT_PRUNE = 0.0


def hash_password(password: str) -> str:
    if not 12 <= len(password) <= 128:
        raise ValueError('Password must contain 12-128 characters')
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, _ITERATIONS)
    return 'pbkdf2_sha256$%d$%s$%s' % (_ITERATIONS, base64.urlsafe_b64encode(salt).decode(), base64.urlsafe_b64encode(dk).decode())


def verify_password(password: str, stored: str) -> bool:
    try:
        name, rounds, salt, digest = stored.split('$')
        if name != 'pbkdf2_sha256':
            return False
        candidate = hashlib.pbkdf2_hmac('sha256', password.encode(), base64.urlsafe_b64decode(salt), int(rounds))
        return hmac.compare_digest(candidate, base64.urlsafe_b64decode(digest))
    except (ValueError, TypeError):
        return False


def _secret() -> str:
    if len(config.JWT_SECRET) < 32 or config.JWT_SECRET.startswith('REPLACE'):
        raise RuntimeError('Set JWT_SECRET with at least 32 random characters in .env')
    return config.JWT_SECRET


def make_token(user: User, session_id: str, token_type: str, minutes: int) -> str:
    t = datetime.now(timezone.utc)
    return jwt.encode({'sub': str(user.id), 'sid': session_id, 'typ': token_type, 'iat': t, 'nbf': t, 'exp': t + timedelta(minutes=minutes)}, _secret(), algorithm='HS256')


def decode_token(token: str, token_type='access') -> dict:
    try:
        payload = jwt.decode(token, _secret(), algorithms=['HS256'], options={'require': ['exp', 'iat', 'sub', 'sid', 'typ']})
        if payload['typ'] != token_type:
            raise jwt.InvalidTokenError('Incorrect token type')
        return payload
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail='Invalid or expired token') from exc


def current_user(request: Request, db: DBSession = Depends(get_db)) -> User:
    header = request.headers.get('Authorization', '')
    if not header.startswith('Bearer '):
        raise HTTPException(401, 'Authentication required')
    p = decode_token(header[7:])
    s = db.get(Session, p['sid'])
    u = db.get(User, int(p['sub']))
    if not s or s.revoked or not u or not u.active or s.user_id != u.id:
        raise HTTPException(401, 'Session revoked or user disabled')
    expiry = s.expires_at
    expiry = expiry.replace(tzinfo=timezone.utc) if expiry.tzinfo is None else expiry
    if expiry <= datetime.now(timezone.utc):
        raise HTTPException(401, 'Session expired')
    request.state.user = u
    request.state.session_id = s.id
    return u


def has_permission(db: DBSession, user: User, code: str) -> bool:
    if user.role.name == 'superadmin':
        return True
    codes = db.scalars(select(Permission.code).join(RolePermission, RolePermission.permission_id == Permission.id).where(RolePermission.role_id == user.role_id)).all()
    return code in codes or '*' in codes


def authorize(code: str):
    def check(request: Request, db: DBSession = Depends(get_db), user: User = Depends(current_user)) -> User:
        if not has_permission(db, user, code):
            from app.audit.events import log_event
            log_event(db, request, 'authorization', 'denied', code, 'denied', False, status_code=403)
            db.commit()
            raise HTTPException(403, 'Insufficient permissions')
        return user
    return check


def rate_limit(key: str, limit: int = 6, window: int = 60):
    global _NEXT_PRUNE
    now_t = time.monotonic()
    with _RATE_LOCK:
        if now_t >= _NEXT_PRUNE:
            for expired in [name for name, hits in _FAILURES.items() if now_t - hits[-1] > 300]:
                del _FAILURES[expired]
            _NEXT_PRUNE = now_t + 60
        times = _FAILURES[key]
        while times and now_t - times[0] > window:
            times.popleft()
        if len(times) >= limit:
            raise HTTPException(429, 'Too many requests, retry later')
        times.append(now_t)


def validate_cve(s: str) -> str:
    if not CVE_PATTERN.fullmatch(s.strip().upper()):
        raise HTTPException(422, 'CVE must match CVE-YYYY-NNNN format')
    return s.strip().upper()
