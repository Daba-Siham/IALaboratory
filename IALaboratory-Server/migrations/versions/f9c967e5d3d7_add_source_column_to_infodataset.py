"""add source column to InfoDataset

Revision ID: f9c967e5d3d7
Revises: 01bd4bba1d24
Create Date: 2025-09-14 04:21:58.758749
"""
from alembic import op
import sqlalchemy as sa

# Révisions Alembic
revision = 'f9c967e5d3d7'
down_revision = '01bd4bba1d24'
branch_labels = None
depends_on = None

def upgrade():
    # Ajoute la colonne source
    op.add_column('info_dataset', sa.Column('source', sa.String(length=20), nullable=True))

    # Initialise toutes les lignes existantes avec "raw"
    op.execute("UPDATE info_dataset SET source = 'raw' WHERE source IS NULL")

def downgrade():
    # Supprime la colonne si on revient en arrière
    op.drop_column('info_dataset', 'source')
