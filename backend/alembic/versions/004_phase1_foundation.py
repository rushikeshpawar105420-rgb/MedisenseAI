"""Phase 1 — architecture & database foundation (additive only)

Revision ID: 004_phase1_foundation
Revises: 003_add_users
Create Date: 2026-08-20

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '004_phase1_foundation'
down_revision: Union[str, Sequence[str], None] = '003_add_users'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # ── doctor_patient_assignments ──────────────────────────────────────
    op.create_table(
        'doctor_patient_assignments',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('doctor_id', sa.UUID(), nullable=False),
        sa.Column('patient_id', sa.UUID(), nullable=False),
        sa.Column('assigned_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('unassigned_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['doctor_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_doctor_patient_assignments_doctor_id'), 'doctor_patient_assignments', ['doctor_id'])
    op.create_index(op.f('ix_doctor_patient_assignments_patient_id'), 'doctor_patient_assignments', ['patient_id'])
    op.create_index(op.f('ix_doctor_patient_assignments_is_active'), 'doctor_patient_assignments', ['is_active'])
    op.create_index('ix_dpa_patient_active', 'doctor_patient_assignments', ['patient_id', 'is_active'])
    op.create_index('ix_dpa_doctor_active', 'doctor_patient_assignments', ['doctor_id', 'is_active'])

    # ── nurse_ward_assignments ──────────────────────────────────────────
    op.create_table(
        'nurse_ward_assignments',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('nurse_id', sa.UUID(), nullable=False),
        sa.Column('ward', sa.String(length=50), nullable=False),
        sa.Column('assigned_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('unassigned_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['nurse_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_nurse_ward_assignments_nurse_id'), 'nurse_ward_assignments', ['nurse_id'])
    op.create_index(op.f('ix_nurse_ward_assignments_ward'), 'nurse_ward_assignments', ['ward'])
    op.create_index('ix_nwa_ward_active', 'nurse_ward_assignments', ['ward', 'is_active'])
    op.create_index('ix_nwa_nurse_active', 'nurse_ward_assignments', ['nurse_id', 'is_active'])

    # ── patient_documents ────────────────────────────────────────────────
    op.create_table(
        'patient_documents',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('patient_id', sa.UUID(), nullable=False),
        sa.Column('uploaded_by', sa.UUID(), nullable=True),
        sa.Column('document_type', sa.String(length=50), nullable=False),
        sa.Column('file_name', sa.String(length=255), nullable=False),
        sa.Column('file_path', sa.String(length=500), nullable=False),
        sa.Column('notes', sa.String(length=500), nullable=True),
        sa.Column('uploaded_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_patient_documents_patient_id'), 'patient_documents', ['patient_id'])
    op.create_index(op.f('ix_patient_documents_uploaded_at'), 'patient_documents', ['uploaded_at'])
    op.create_index('ix_patient_documents_patient_uploaded', 'patient_documents', ['patient_id', 'uploaded_at'])

    # ── appointments ─────────────────────────────────────────────────────
    op.create_table(
        'appointments',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('patient_id', sa.UUID(), nullable=False),
        sa.Column('doctor_id', sa.UUID(), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('time', sa.Time(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False, server_default='SCHEDULED'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['doctor_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_appointments_patient_id'), 'appointments', ['patient_id'])
    op.create_index(op.f('ix_appointments_doctor_id'), 'appointments', ['doctor_id'])
    op.create_index(op.f('ix_appointments_status'), 'appointments', ['status'])
    op.create_index('ix_appointments_doctor_date', 'appointments', ['doctor_id', 'date'])
    op.create_index('ix_appointments_patient_date', 'appointments', ['patient_id', 'date'])

    # ── instructions ─────────────────────────────────────────────────────
    op.create_table(
        'instructions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('sender_id', sa.UUID(), nullable=True),
        sa.Column('recipient_id', sa.UUID(), nullable=True),
        sa.Column('recipient_role', sa.String(length=20), nullable=True),
        sa.Column('patient_id', sa.UUID(), nullable=True),
        sa.Column('message', sa.String(length=1000), nullable=False),
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['sender_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['recipient_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_instructions_sender_id'), 'instructions', ['sender_id'])
    op.create_index(op.f('ix_instructions_recipient_id'), 'instructions', ['recipient_id'])
    op.create_index(op.f('ix_instructions_patient_id'), 'instructions', ['patient_id'])
    op.create_index('ix_instructions_recipient_read', 'instructions', ['recipient_id', 'read_at'])
    op.create_index('ix_instructions_role_read', 'instructions', ['recipient_role', 'read_at'])

    # ── model_versions ───────────────────────────────────────────────────
    op.create_table(
        'model_versions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('version', sa.String(length=20), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=True),
        sa.Column('artifact_path', sa.String(length=500), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('trained_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_model_versions_version'), 'model_versions', ['version'], unique=True)
    op.create_index(op.f('ix_model_versions_is_active'), 'model_versions', ['is_active'])

    # ── new columns on existing `patients` table (nullable, non-breaking) ─
    op.add_column('patients', sa.Column('admitted_by', sa.UUID(), nullable=True))
    op.add_column('patients', sa.Column('released_by', sa.UUID(), nullable=True))
    op.add_column('patients', sa.Column('released_at', sa.DateTime(timezone=True), nullable=True))
    op.create_foreign_key('fk_patients_admitted_by_users', 'patients', 'users', ['admitted_by'], ['id'], ondelete='SET NULL')
    op.create_foreign_key('fk_patients_released_by_users', 'patients', 'users', ['released_by'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    """Downgrade schema."""

    # ── patients columns ─────────────────────────────────────────────────
    op.drop_constraint('fk_patients_released_by_users', 'patients', type_='foreignkey')
    op.drop_constraint('fk_patients_admitted_by_users', 'patients', type_='foreignkey')
    op.drop_column('patients', 'released_at')
    op.drop_column('patients', 'released_by')
    op.drop_column('patients', 'admitted_by')

    # ── model_versions ───────────────────────────────────────────────────
    op.drop_index(op.f('ix_model_versions_is_active'), table_name='model_versions')
    op.drop_index(op.f('ix_model_versions_version'), table_name='model_versions')
    op.drop_table('model_versions')

    # ── instructions ─────────────────────────────────────────────────────
    op.drop_index('ix_instructions_role_read', table_name='instructions')
    op.drop_index('ix_instructions_recipient_read', table_name='instructions')
    op.drop_index(op.f('ix_instructions_patient_id'), table_name='instructions')
    op.drop_index(op.f('ix_instructions_recipient_id'), table_name='instructions')
    op.drop_index(op.f('ix_instructions_sender_id'), table_name='instructions')
    op.drop_table('instructions')

    # ── appointments ─────────────────────────────────────────────────────
    op.drop_index('ix_appointments_patient_date', table_name='appointments')
    op.drop_index('ix_appointments_doctor_date', table_name='appointments')
    op.drop_index(op.f('ix_appointments_status'), table_name='appointments')
    op.drop_index(op.f('ix_appointments_doctor_id'), table_name='appointments')
    op.drop_index(op.f('ix_appointments_patient_id'), table_name='appointments')
    op.drop_table('appointments')

    # ── patient_documents ────────────────────────────────────────────────
    op.drop_index('ix_patient_documents_patient_uploaded', table_name='patient_documents')
    op.drop_index(op.f('ix_patient_documents_uploaded_at'), table_name='patient_documents')
    op.drop_index(op.f('ix_patient_documents_patient_id'), table_name='patient_documents')
    op.drop_table('patient_documents')

    # ── nurse_ward_assignments ───────────────────────────────────────────
    op.drop_index('ix_nwa_nurse_active', table_name='nurse_ward_assignments')
    op.drop_index('ix_nwa_ward_active', table_name='nurse_ward_assignments')
    op.drop_index(op.f('ix_nurse_ward_assignments_ward'), table_name='nurse_ward_assignments')
    op.drop_index(op.f('ix_nurse_ward_assignments_nurse_id'), table_name='nurse_ward_assignments')
    op.drop_table('nurse_ward_assignments')

    # ── doctor_patient_assignments ──────────────────────────────────────
    op.drop_index('ix_dpa_doctor_active', table_name='doctor_patient_assignments')
    op.drop_index('ix_dpa_patient_active', table_name='doctor_patient_assignments')
    op.drop_index(op.f('ix_doctor_patient_assignments_is_active'), table_name='doctor_patient_assignments')
    op.drop_index(op.f('ix_doctor_patient_assignments_patient_id'), table_name='doctor_patient_assignments')
    op.drop_index(op.f('ix_doctor_patient_assignments_doctor_id'), table_name='doctor_patient_assignments')
    op.drop_table('doctor_patient_assignments')