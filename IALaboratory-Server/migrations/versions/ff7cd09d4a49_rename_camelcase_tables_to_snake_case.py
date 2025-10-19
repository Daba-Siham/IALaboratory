"""rename CamelCase tables to snake_case

Revision ID: ff7cd09d4a49
Revises: 200a4d9ac0cd
Create Date: 2025-08-31 21:24:46.737956
"""
from alembic import op

# revision identifiers, used by Alembic.
revision = 'ff7cd09d4a49'
down_revision = '200a4d9ac0cd'
branch_labels = None
depends_on = None


def upgrade():
    # Renommer les tables CamelCase en snake_case
    op.rename_table('billingProfiles', 'billing_profiles')
    op.rename_table('passwordResets', 'password_resets')
    op.rename_table('paymentWebhooks', 'payment_webhooks')
    op.rename_table('requestAnalyses', 'request_analyses')
    op.rename_table('requestDecisions', 'request_decisions')
    op.rename_table('requestHyperparameters', 'request_hyperparameters')
    op.rename_table('requestModels', 'request_models')
    op.rename_table('trainingRequests', 'training_requests')
    op.rename_table('trainingResults', 'training_results')
    # Les autres tables sont déjà en snake_case : users, models, datasets, info_dataset, preprocessing, payments, invoices, refunds, notifications


def downgrade():
    # Revenir aux noms CamelCase
    op.rename_table('billing_profiles', 'billingProfiles')
    op.rename_table('password_resets', 'passwordResets')
    op.rename_table('payment_webhooks', 'paymentWebhooks')
    op.rename_table('request_analyses', 'requestAnalyses')
    op.rename_table('request_decisions', 'requestDecisions')
    op.rename_table('request_hyperparameters', 'requestHyperparameters')
    op.rename_table('request_models', 'requestModels')
    op.rename_table('training_requests', 'trainingRequests')
    op.rename_table('training_results', 'trainingResults')

    # ### end Alembic commands ###
