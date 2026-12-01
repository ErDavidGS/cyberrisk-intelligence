import hashlib
import secrets
import smtplib
from email.message import EmailMessage
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session as DBSession
from sqlalchemy import select
from app.core.database import get_db
from app.core import config
from app.core.security import hash_password, verify_password, current_user, decode_token, make_token, rate_limit, authorize, has_permission
from app.models.entities import User, Session, PasswordReset, Permission, RolePermission
from app.schemas.inputs import LoginInput, PasswordRecoveryInput, ResetPasswordInput, AccountInput, AssignRoleInput, PermissionsInput
from app.audit.events import log_event

router = APIRouter(prefix='/api/v1/auth', tags=['authentication'])
users_router = APIRouter(prefix='/api/v1/access', tags=['access-control'])


def safe_user(user):
    return {'id': user.id, 'email': user.email, 'full_name': user.full_name, 'active': user.active, 'role_id': user.role_id, 'role': user.role.name}


def set_refresh_cookie(response: Response, token: str):
    response.set_cookie('cyberrisk_refresh', token, max_age=config.REFRESH_EXP_DAYS * 86400, httponly=True,
                        secure=config.APP_ENV == 'production', samesite='strict', path='/api/v1/auth')


@router.post('/login')
def login(body: LoginInput, request: Request, response: Response, db: DBSession = Depends(get_db)):
    address = request.client.host if request.client else 'local'
    email = body.email.strip().lower()
    rate_limit('login-ip:' + address, 80, 60)
    rate_limit('login-id:' + hashlib.sha256(email.encode()).hexdigest(), 12, 60)
    user = db.scalar(select(User).where(User.email == email))
    if not user or not user.active or not verify_password(body.password, user.password_hash):
        log_event(db, request, 'auth', 'login', outcome='denied', authorized=False, status_code=401)
        db.commit()
        raise HTTPException(401, 'Invalid credentials')
    sid = secrets.token_hex(24)
    db.add(Session(id=sid, user_id=user.id, expires_at=datetime.now(timezone.utc) + timedelta(days=config.REFRESH_EXP_DAYS),
                   ip_address=request.client.host if request.client else None,
                   user_agent=request.headers.get('user-agent', '')[:256]))
    user.last_login_at = datetime.now(timezone.utc)
    request.state.session_id = sid
    log_event(db, request, 'auth', 'login', str(user.id), user=user)
    db.commit()
    set_refresh_cookie(response, make_token(user, sid, 'refresh', config.REFRESH_EXP_DAYS * 1440))
    return {'access_token': make_token(user, sid, 'access', config.JWT_EXP_MINUTES), 'token_type': 'bearer', 'user': safe_user(user)}


@router.post('/refresh')
def refresh(request: Request, response: Response, optional: bool = False, db: DBSession = Depends(get_db)):
    origin = request.headers.get('origin')
    if origin and origin not in config.CORS_ORIGINS:
        raise HTTPException(403, 'Invalid request origin')
    token = request.cookies.get('cyberrisk_refresh', '')
    if not token and optional:
        return Response(status_code=204)
    p = decode_token(token, 'refresh')
    sess = db.scalar(select(Session).where(Session.id == p['sid']).with_for_update())
    user = db.get(User, int(p['sub']))
    if not user or not user.active or not sess or sess.revoked or sess.user_id != user.id:
        raise HTTPException(401, 'Session expired')
    exp = sess.expires_at.replace(tzinfo=timezone.utc) if sess.expires_at.tzinfo is None else sess.expires_at
    if exp <= datetime.now(timezone.utc):
        raise HTTPException(401, 'Session expired')
    # Rotate session identity to prevent refresh token reuse.
    sess.revoked = True
    sid = secrets.token_hex(24)
    db.add(Session(id=sid, user_id=user.id, expires_at=datetime.now(timezone.utc) + timedelta(days=config.REFRESH_EXP_DAYS),
                   ip_address=request.client.host if request.client else None))
    request.state.session_id = sid
    log_event(db, request, 'auth', 'refresh', str(user.id), user=user)
    db.commit()
    set_refresh_cookie(response, make_token(user, sid, 'refresh', config.REFRESH_EXP_DAYS * 1440))
    return {'access_token': make_token(user, sid, 'access', config.JWT_EXP_MINUTES), 'token_type': 'bearer', 'user': safe_user(user)}


@router.post('/logout')
def logout(request: Request, response: Response, db: DBSession = Depends(get_db), user: User = Depends(current_user)):
    sess = db.get(Session, request.state.session_id)
    if sess:
        sess.revoked = True
    log_event(db, request, 'auth', 'logout', str(user.id))
    db.commit()
    response.delete_cookie('cyberrisk_refresh', path='/api/v1/auth')
    return {'ok': True}


@router.get('/me')
def me(request: Request, db: DBSession = Depends(get_db), user: User = Depends(current_user)):
    permissions = list(db.scalars(select(Permission.code).join(RolePermission, RolePermission.permission_id == Permission.id).where(RolePermission.role_id == user.role_id)))
    return {**safe_user(user), 'permissions': permissions}


@router.post('/recover')
def recover(body: PasswordRecoveryInput, request: Request, db: DBSession = Depends(get_db)):
    rate_limit('recover:' + (request.client.host if request.client else 'local'), 5, 300)
    user = db.scalar(select(User).where(User.email == body.email.strip().lower(), User.active == True))
    if user and config.SMTP_HOST and config.SMTP_FROM:
        token = secrets.token_urlsafe(36)
        db.add(PasswordReset(user_id=user.id, token_hash=hashlib.sha256(token.encode()).hexdigest(),
                             expires_at=datetime.now(timezone.utc) + timedelta(minutes=20)))
        msg = EmailMessage()
        msg['Subject'] = 'CyberRisk password recovery'
        msg['From'] = config.SMTP_FROM
        msg['To'] = user.email
        msg.set_content(f'Reset your password within 20 minutes: {config.FRONTEND_URL}/reset?token={token}')
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=10) as smtp:
            smtp.starttls()
            if config.SMTP_USER:
                smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
            smtp.send_message(msg)
        db.commit()
    return {'message': 'If the account exists and recovery mail is configured, a link has been sent.'}


@router.post('/reset')
def reset_password(body: ResetPasswordInput, request: Request, db: DBSession = Depends(get_db)):
    rate_limit('reset:' + (request.client.host if request.client else 'local'), 12, 60)
    digest = hashlib.sha256(body.token.encode()).hexdigest()
    req = db.scalar(select(PasswordReset).where(PasswordReset.token_hash == digest, PasswordReset.used == False).with_for_update())
    if not req:
        raise HTTPException(400, 'Invalid recovery token')
    exp = req.expires_at.replace(tzinfo=timezone.utc) if req.expires_at.tzinfo is None else req.expires_at
    if exp <= datetime.now(timezone.utc):
        raise HTTPException(400, 'Expired recovery token')
    user = db.get(User, req.user_id)
    user.password_hash = hash_password(body.new_password)
    req.used = True
    for s in db.scalars(select(Session).where(Session.user_id == user.id)):
        s.revoked = True
    log_event(db, request, 'auth', 'password_reset', str(user.id), user=user)
    db.commit()
    return {'ok': True}


@users_router.get('/users')
def users(db: DBSession = Depends(get_db), user: User = Depends(authorize('users:read'))):
    return [safe_user(u) for u in db.scalars(select(User).order_by(User.id))]


@users_router.post('/users', status_code=201)
def create_user(body: AccountInput, request: Request, db: DBSession = Depends(get_db), user: User = Depends(authorize('users:create'))):
    if db.scalar(select(User).where(User.email == body.email.strip().lower())):
        raise HTTPException(409, 'Email already registered')
    from app.models.entities import Role
    if not db.get(Role, body.role_id):
        raise HTTPException(422, 'Unknown role')
    u = User(email=body.email.strip().lower(), full_name=body.full_name, password_hash=hash_password(body.password),
             role_id=body.role_id, active=body.active)
    db.add(u); db.flush()
    log_event(db, request, 'users', 'create', str(u.id)); db.commit()
    return safe_user(u)


@users_router.patch('/users/{user_id}')
def update_user(user_id: int, body: dict, request: Request, db: DBSession = Depends(get_db), user: User = Depends(authorize('users:update'))):
    u = db.get(User, user_id)
    if not u: raise HTTPException(404, 'User not found')
    allowed = {'full_name', 'active', 'role_id'}
    if not body or not set(body) <= allowed:
        raise HTTPException(422, 'Only full_name, active and role_id may be updated')
    if user.id == u.id and ('active' in body and not body['active'] or 'role_id' in body and body['role_id'] != u.role_id):
        raise HTTPException(403, 'Cannot revoke your own administrator access')
    from app.models.entities import Role
    if 'role_id' in body and not db.get(Role, int(body['role_id'])):
        raise HTTPException(422, 'Unknown role')
    for k,v in body.items(): setattr(u,k,v)
    if body.get('active') is False:
        for sess in db.scalars(select(Session).where(Session.user_id == u.id)): sess.revoked = True
    log_event(db, request, 'users', 'update', str(u.id), details={'fields': list(body)}); db.commit()
    return safe_user(u)


@users_router.get('/roles')
def roles(db: DBSession = Depends(get_db), user: User = Depends(authorize('roles:read'))):
    from app.models.entities import Role
    return [{'id': r.id, 'name': r.name, 'description': r.description, 'permissions': [p.code for p in db.scalars(select(Permission).join(RolePermission, RolePermission.permission_id == Permission.id).where(RolePermission.role_id == r.id))]} for r in db.scalars(select(Role).order_by(Role.id))]


@users_router.put('/roles/{role_id}/permissions')
def assign_permissions(role_id: int, body: PermissionsInput, request: Request, db: DBSession = Depends(get_db), user: User = Depends(authorize('roles:manage'))):
    from app.models.entities import Role
    role = db.get(Role, role_id)
    if not role or role.name == 'superadmin': raise HTTPException(400, 'Cannot edit this role')
    mapping = {p.code:p.id for p in db.scalars(select(Permission))}
    if set(body.codes) - set(mapping): raise HTTPException(422, 'Unknown permission code')
    for rp in db.scalars(select(RolePermission).where(RolePermission.role_id == role_id)): db.delete(rp)
    db.flush()
    for code in set(body.codes): db.add(RolePermission(role_id=role_id, permission_id=mapping[code]))
    log_event(db, request, 'roles', 'update_permissions', str(role_id), details={'count':len(body.codes)}); db.commit()
    return {'role': role.name, 'permissions': body.codes}
