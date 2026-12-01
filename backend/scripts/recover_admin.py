"""Recover an existing administrator from the local operator's terminal."""
import getpass
import warnings

from sqlalchemy import select, update
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.audit.events import log_event
from app.core.config import DATABASE_URL
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.entities import Role, Session as LoginSession, User


def recover_admin(db: Session, email: str, password: str) -> None:
    user = db.scalar(select(User).join(Role).where(
        Role.name == 'superadmin', User.active.is_(True), User.email == email.strip().lower(),
    ).with_for_update(of=User))
    if user is None:
        raise ValueError('La cuenta indicada no es un administrador activo.')
    user.password_hash = hash_password(password)
    db.execute(update(LoginSession).where(LoginSession.user_id == user.id).values(revoked=True))
    log_event(db, None, 'auth', 'admin_recovery', str(user.id), details={'channel': 'local_console'})


def main() -> None:
    url = make_url(DATABASE_URL)
    if url.get_backend_name() != 'postgresql' or url.host not in {'localhost', '127.0.0.1', '::1'}:
        raise SystemExit('La recuperación por consola requiere PostgreSQL local.')
    email = input('Correo del administrador existente: ')
    with warnings.catch_warnings():
        warnings.simplefilter('error', getpass.GetPassWarning)
        try:
            password = getpass.getpass('Nueva contraseña (12–128 caracteres): ')
            confirmation = getpass.getpass('Repite la contraseña: ')
        except getpass.GetPassWarning as exc:
            raise SystemExit('Abre PowerShell en una ventana interactiva para ocultar la contraseña.') from exc
    if password != confirmation or not 12 <= len(password) <= 128:
        raise SystemExit('Las contraseñas deben coincidir y tener entre 12 y 128 caracteres.')
    if input('Escribe RECUPERAR para autorizar el cambio y cerrar las sesiones: ') != 'RECUPERAR':
        raise SystemExit('Recuperación cancelada.')
    try:
        with SessionLocal.begin() as db:
            recover_admin(db, email, password)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    print('Contraseña actualizada. La cuenta y sus permisos se conservan.')


if __name__ == '__main__':
    main()
