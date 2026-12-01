"""Emit PostgreSQL DDL from the same SQLAlchemy metadata used by Alembic."""
from pathlib import Path
from sqlalchemy.schema import CreateTable,CreateIndex
from sqlalchemy.dialects import postgresql
from app.core.database import Base
from app.models import entities

def generate():
    statements=['-- Generated from SQLAlchemy Base.metadata, PostgreSQL 15+', '-- Create the database separately, then run this script only on an empty database.']
    for table in Base.metadata.sorted_tables:
        statements.append(str(CreateTable(table).compile(dialect=postgresql.dialect()))+';')
        for idx in table.indexes:
            statements.append(str(CreateIndex(idx).compile(dialect=postgresql.dialect()))+';')
    path=Path(__file__).resolve().parents[2]/'database'/'schema.sql'
    path.write_text('\n\n'.join(statements)+'\n',encoding='utf-8')
    print(f'Schema: {path}; {len(Base.metadata.tables)} tables')
if __name__=='__main__':generate()
