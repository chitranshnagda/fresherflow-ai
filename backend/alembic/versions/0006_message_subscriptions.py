from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"


def upgrade():
    op.create_table(
        "message_subscriptions",
        sa.Column("subject", sa.String(100), primary_key=True),
        sa.Column("channel", sa.String(12), primary_key=True),
        sa.Column("destination", sa.String(40)),
        sa.Column("challenge", sa.String(64)),
        sa.Column("expires", sa.String(40)),
        sa.Column("since", sa.String(40), nullable=False),
        sa.UniqueConstraint("channel", "destination"),
        sa.UniqueConstraint("channel", "challenge"),
    )


def downgrade():
    op.drop_table("message_subscriptions")
