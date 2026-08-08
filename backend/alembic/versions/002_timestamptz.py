"""Convert DateTime columns to TIMESTAMPTZ

Revision ID: 002_timestamptz
Revises: 928d29830188
Create Date: 2026-06-12
"""
from alembic import op
import sqlalchemy as sa

revision = '002_timestamptz'
down_revision = '928d29830188'

# Tables and their timestamp columns to convert
CONVERSIONS = [
    ('patients',     ['admitted_at', 'created_at', 'updated_at']),
    ('observations', ['recorded_at', 'created_at']),
    ('predictions',  ['predicted_at', 'created_at']),
    ('alerts',       ['acknowledged_at', 'created_at', 'updated_at']),
]

def upgrade():
    for table, columns in CONVERSIONS:
        for col in columns:
            # Cast existing naive timestamps to UTC then to TIMESTAMPTZ
            op.execute(
                f"ALTER TABLE {table} "
                f"ALTER COLUMN {col} TYPE TIMESTAMPTZ "
                f"USING {col} AT TIME ZONE 'UTC'"
            )

def downgrade():
    for table, columns in CONVERSIONS:
        for col in columns:
            op.execute(
                f"ALTER TABLE {table} "
                f"ALTER COLUMN {col} TYPE TIMESTAMP WITHOUT TIME ZONE "
                f"USING {col} AT TIME ZONE 'UTC'"
            )