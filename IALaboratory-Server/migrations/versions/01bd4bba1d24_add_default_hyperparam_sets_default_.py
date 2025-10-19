"""add default_hyperparam_sets & default_hyperparameters, drop models.default_params

Revision ID: 01bd4bba1d24
Revises: <ff7cd09d4a49>
Create Date: 2025-09-11

"""
from alembic import op
import sqlalchemy as sa


# Identifiants de migration
revision = "01bd4bba1d24"
down_revision = "ff7cd09d4a49"
branch_labels = None
depends_on = None


def upgrade():
    # 1) Supprimer l’ancienne colonne
    with op.batch_alter_table("models") as batch_op:
        batch_op.drop_column("default_params")

    # 2) Créer la table des sets de defaults
    op.create_table(
        "default_hyperparam_sets",
        sa.Column("set_id", sa.Integer, primary_key=True),
        sa.Column("model_id", sa.Integer, sa.ForeignKey("models.model_id", ondelete="CASCADE"), nullable=False),
        sa.Column("task_type", sa.String(30), nullable=False),
        sa.Column("classification_type", sa.String(30), nullable=True),
        sa.Column("optimization_method", sa.String(30), nullable=False, server_default="none"),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint(
            "model_id", "task_type", "classification_type", "optimization_method",
            name="uq_default_set_signature"
        )
    )

    # 3) Créer la table des hyperparamètres par défaut
    op.create_table(
        "default_hyperparameters",
        sa.Column("default_id", sa.Integer, primary_key=True),
        sa.Column("set_id", sa.Integer, sa.ForeignKey("default_hyperparam_sets.set_id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("default_value", sa.Text, nullable=False)
    )


def downgrade():
    # Supprimer les nouvelles tables
    op.drop_table("default_hyperparameters")
    op.drop_table("default_hyperparam_sets")

    # Remettre la colonne supprimée
    with op.batch_alter_table("models") as batch_op:
        batch_op.add_column(sa.Column("default_params", sa.Text, nullable=True))
