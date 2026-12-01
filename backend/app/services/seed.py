"""Deterministic configuration seed; no synthetic CISA/FIRST scores."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.entities import Role, Permission, RolePermission, User, Asset, Vulnerability, AssetVulnerability
from app.core.security import hash_password

RESOURCES = ['dashboard','assets','vulnerabilities','asset_vulnerabilities','radar','risk','alerts','incidents','tickets','notifications','reports','audit','automation','ai','users','roles','settings','sync_runs','automation_runs','risk_evaluations','kev_entries','epss_scores']
ACTIONS = ['read','create','update','delete','export','manage']
ROLES = ['superadmin','security_admin','analyst','auditor','manager','viewer']

def seed(db: Session, email: str, password: str, add_examples: bool = False):
    for name in ROLES:
        if not db.scalar(select(Role).where(Role.name==name)):
            db.add(Role(name=name, description=name.replace('_',' ').title()))
    db.flush()
    for mod in RESOURCES:
        for action in ACTIONS:
            code = f'{mod}:{action}'
            if not db.scalar(select(Permission).where(Permission.code==code)):
                db.add(Permission(code=code, description=f'{action} {mod}'))
    db.flush()
    perms = {p.code: p.id for p in db.scalars(select(Permission))}
    role_ids = {r.name: r.id for r in db.scalars(select(Role))}
    allowed = {
      'security_admin': [c for c in perms if not c.startswith(('users:', 'roles:'))],
      'analyst': [c for c in perms if (c.split(':')[0] in ['dashboard','assets','vulnerabilities','asset_vulnerabilities','radar','risk','alerts','incidents','tickets','notifications','reports','automation','ai','sync_runs','automation_runs','risk_evaluations','kev_entries','epss_scores'] and c.split(':')[1] in ['read','create','update','export'])],
      'auditor': [c for c in perms if c.endswith(':read') or c in ['audit:export','reports:export','reports:create']],
      'manager': [c for c in perms if c.split(':')[0] in ['dashboard','radar','risk','reports','tickets','alerts','incidents','ai','notifications'] and c.split(':')[1] in ['read','export','create']],
      'viewer': [c for c in perms if c.split(':')[0] in ['dashboard','radar','assets','vulnerabilities','risk','notifications','kev_entries','epss_scores'] and c.endswith(':read')],
    }
    for role_name, codes in allowed.items():
        for code in codes:
            rid = role_ids[role_name]
            if not db.scalar(select(RolePermission.id).where(RolePermission.role_id==rid,RolePermission.permission_id==perms[code])):
                db.add(RolePermission(role_id=rid, permission_id=perms[code]))
    if not db.scalar(select(User).where(User.email==email.lower())):
        db.add(User(email=email.lower(), full_name='System Administrator', password_hash=hash_password(password), role_id=role_ids['superadmin']))
    if add_examples and not db.scalar(select(Asset.id)):
        assets = [Asset(name='Servidor de aplicaciones', hostname='app-interno', owner='Equipo TI', criticality=5),Asset(name='Servidor de base de datos', hostname='db-interna', owner='Equipo TI', criticality=5),Asset(name='Estación de análisis', hostname='ws-sec',owner='Seguridad',criticality=3)]
        db.add_all(assets); db.flush()
        # No fabricated vulnerability IDs or EPSS probabilities are seeded.
    db.commit()
    return {'roles':len(ROLES),'permission_codes':len(perms),'seed_assets':3 if add_examples else 0}
