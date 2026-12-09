import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    op.add_column("jobs", sa.Column("first_seen", sa.String(40)))
    op.execute("UPDATE jobs SET first_seen = verified")


def downgrade():
    op.drop_column("jobs", "first_seen")
