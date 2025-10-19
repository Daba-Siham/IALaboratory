"""add status column to users

Revision ID: 165117749a45
Revises: f9c967e5d3d7
Create Date: 2025-09-21 14:45:50.019940

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '165117749a45'
down_revision = 'f9c967e5d3d7'
branch_labels = None
depends_on = None



def upgrade():
    op.add_column(
        "users",
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
    )


def downgrade():
    op.drop_column("users", "status")
