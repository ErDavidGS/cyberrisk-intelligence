from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from .config import DATABASE_URL

class Base(DeclarativeBase):
    pass

engine_options = {'connect_args': {'check_same_thread': False}} if DATABASE_URL.startswith('sqlite') else {
    'connect_args': {'connect_timeout': 8}, 'pool_size': 5, 'max_overflow': 5, 'pool_recycle': 280, 'pool_timeout': 10,
}
engine = create_engine(DATABASE_URL, pool_pre_ping=True, hide_parameters=True, **engine_options)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
