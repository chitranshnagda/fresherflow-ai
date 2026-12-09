import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade():
    op.add_column("jobs", sa.Column("deadline", sa.String(40)))
    op.create_index("ix_jobs_category", "jobs", ["category"])


def downgrade():
    op.drop_index("ix_jobs_category", table_name="jobs")
    op.drop_column("jobs", "deadline")
