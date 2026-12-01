"""Initial normalized CyberRisk schema. Migrations thereafter use Alembic autogenerate.

Revision ID: 0001_initial
Revises:
Create Date: 2026-11-04
"""
from alembic import op
from app.core.database import Base
from app.models import entities
revision='0001_initial'
down_revision=None
branch_labels=None
depends_on=None

def upgrade():
    # SQLAlchemy metadata defines every FK, uniqueness constraint and index.
    Base.metadata.create_all(bind=op.get_bind(), checkfirst=True)

def downgrade():
    Base.metadata.drop_all(bind=op.get_bind(), checkfirst=True)
