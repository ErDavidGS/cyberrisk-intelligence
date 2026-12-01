"""Alternative to n8n scheduling. Windows Task Scheduler can run daily."""
from app.core.database import SessionLocal
from app.services.radar import sync_sources
if __name__=='__main__':
    with SessionLocal() as db:print(sync_sources(db))
