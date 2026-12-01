from sqlalchemy import select

from app.core.security import verify_password
from app.models.entities import AuditLog, Session, User
from scripts.recover_admin import recover_admin


def test_recovery_updates_only_existing_admin_and_revokes_session(client, db, auth_headers):
    user = db.scalar(select(User).where(User.email == 'admin@example.test'))
    identity = user.id, user.role_id
    passphrase = 'test-only-new-passphrase'
    recover_admin(db, user.email, passphrase)
    db.commit()

    assert (user.id, user.role_id) == identity
    assert verify_password(passphrase, user.password_hash)
    assert db.scalar(select(Session).where(Session.user_id == user.id)).revoked
    assert client.get('/api/v1/auth/me', headers=auth_headers).status_code == 401
    entry = db.scalar(select(AuditLog).where(AuditLog.action == 'admin_recovery'))
    assert entry.resource == str(user.id)
    assert entry.details == {'channel': 'local_console'}
