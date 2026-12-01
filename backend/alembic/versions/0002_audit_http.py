"""Add request metadata to new audit events; keep historical rows intact."""
import sqlalchemy as sa
from alembic import op

revision = '0002_audit_http'
down_revision = '0001_initial'
branch_labels = None
depends_on = None


def upgrade():
    # The initial revision creates tables from the current model on fresh databases.
    existing = {column['name'] for column in sa.inspect(op.get_bind()).get_columns('audit_logs')}
    for name, type_ in [('http_method', sa.String(10)), ('status_code', sa.Integer()),
                        ('correlation_id', sa.String(32))]:
        if name not in existing:
            op.add_column('audit_logs', sa.Column(name, type_, nullable=True))


def downgrade():
    for name in ('correlation_id', 'status_code', 'http_method'):
        op.drop_column('audit_logs', name)
