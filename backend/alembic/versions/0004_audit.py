import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade():
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("subject", sa.String(100)),
        sa.Column("action", sa.String(40), nullable=False),
        sa.Column("occurred", sa.String(40), nullable=False),
    )
    op.create_index("ix_audit_events_subject", "audit_events", ["subject"])


def downgrade():
    op.drop_table("audit_events")
