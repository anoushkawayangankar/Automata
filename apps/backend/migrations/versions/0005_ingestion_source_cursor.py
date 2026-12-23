"""Keep the source cursor separate from staged record contents."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("ingestion_jobs", sa.Column("source_cursor", sa.String(200)))


def downgrade() -> None:
    op.drop_column("ingestion_jobs", "source_cursor")
