"""Apply production migrations and initialize the first administrator once."""
import os

from alembic import command
from alembic.config import Config
from sqlalchemy import select, text

from app.core import config
from app.core.database import SessionLocal
from app.models.entities import User
from app.services.seed import seed


def main():
    config.validate_production()
    command.upgrade(Config('alembic.ini'), 'head')
    with SessionLocal() as db:
        db.execute(text('select pg_advisory_xact_lock(809, hashtext(current_schema()))'))
        if db.scalar(select(User.id).limit(1)) is not None:
            return
        email = os.getenv('SEED_ADMIN_EMAIL', '').strip()
        password = os.getenv('SEED_ADMIN_PASSWORD', '')
        if not email or len(password) < 12:
            raise RuntimeError('Configure initial administrator email and password')
        seed(db, email, password)


if __name__ == '__main__':
    main()
