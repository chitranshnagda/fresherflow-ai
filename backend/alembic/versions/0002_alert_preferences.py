import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.create_table(
        "alert_preferences",
        sa.Column("subject", sa.String(100), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("cadence", sa.String(10), nullable=False),
        sa.Column("since", sa.String(40), nullable=False),
    )


def downgrade():
    op.drop_table("alert_preferences")
