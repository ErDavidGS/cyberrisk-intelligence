"""Destructive development-only DB reset, requiring typed confirmation."""
from app.core.database import engine,Base
from app.core import config
from app.models import entities

if __name__=='__main__':
    if config.APP_ENV!='development':raise SystemExit('Reset is disabled outside development')
    if input('DANGER: erase ALL data. Type RESET-CYBERRISK to continue: ')!='RESET-CYBERRISK':raise SystemExit('Aborted')
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    print('Empty tables created; re-run python -m scripts.seed')
