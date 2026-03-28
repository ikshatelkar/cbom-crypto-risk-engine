"""initial schema

Revision ID: 20260326_0001
Revises: 
Create Date: 2026-03-26
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260326_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "services",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("environment", sa.String(length=64), nullable=False),
        sa.Column("owner", sa.String(length=255), nullable=True),
        sa.Column("data_sensitivity", sa.String(length=32), nullable=False),
        sa.Column("criticality", sa.String(length=32), nullable=False),
        sa.Column("raw_cbom", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_services_name", "services", ["name"])

    op.create_table(
        "endpoints",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("service_id", sa.Integer(), sa.ForeignKey("services.id", ondelete="CASCADE"), nullable=False),
        sa.Column("uri", sa.String(length=500), nullable=False),
        sa.Column("is_public", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_endpoints_service_id", "endpoints", ["service_id"])

    op.create_table(
        "protocols",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("endpoint_id", sa.Integer(), sa.ForeignKey("endpoints.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tls_version", sa.String(length=32), nullable=False),
        sa.Column("cipher_suite", sa.String(length=255), nullable=False),
    )
    op.create_index("ix_protocols_endpoint_id", "protocols", ["endpoint_id"])

    op.create_table(
        "libraries",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("service_id", sa.Integer(), sa.ForeignKey("services.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("version", sa.String(length=64), nullable=False),
    )
    op.create_index("ix_libraries_service_id", "libraries", ["service_id"])
    op.create_index("ix_libraries_name", "libraries", ["name"])

    op.create_table(
        "algorithms",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("service_id", sa.Integer(), sa.ForeignKey("services.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("algorithm_type", sa.String(length=64), nullable=False),
        sa.Column("purpose", sa.String(length=128), nullable=False),
    )
    op.create_index("ix_algorithms_service_id", "algorithms", ["service_id"])

    op.create_table(
        "keys_certs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("service_id", sa.Integer(), sa.ForeignKey("services.id", ondelete="CASCADE"), nullable=False),
        sa.Column("key_algorithm", sa.String(length=64), nullable=False),
        sa.Column("key_size", sa.Integer(), nullable=False),
        sa.Column("cert_expiry", sa.DateTime(), nullable=True),
        sa.Column("issuer", sa.String(length=255), nullable=True),
        sa.Column("storage", sa.String(length=64), nullable=False),
    )
    op.create_index("ix_keys_certs_service_id", "keys_certs", ["service_id"])

    op.create_table(
        "findings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("finding_id", sa.String(length=64), nullable=False),
        sa.Column("service_id", sa.Integer(), sa.ForeignKey("services.id", ondelete="CASCADE"), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("policy_reference", sa.String(length=255), nullable=False),
        sa.Column("remediation", sa.Text(), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("priority_band", sa.String(length=8), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_findings_service_id", "findings", ["service_id"])
    op.create_index("ix_findings_finding_id", "findings", ["finding_id"], unique=True)
    op.create_index("ix_findings_severity", "findings", ["severity"])


def downgrade() -> None:
    op.drop_index("ix_findings_severity", table_name="findings")
    op.drop_index("ix_findings_finding_id", table_name="findings")
    op.drop_index("ix_findings_service_id", table_name="findings")
    op.drop_table("findings")

    op.drop_index("ix_keys_certs_service_id", table_name="keys_certs")
    op.drop_table("keys_certs")

    op.drop_index("ix_algorithms_service_id", table_name="algorithms")
    op.drop_table("algorithms")

    op.drop_index("ix_libraries_name", table_name="libraries")
    op.drop_index("ix_libraries_service_id", table_name="libraries")
    op.drop_table("libraries")

    op.drop_index("ix_protocols_endpoint_id", table_name="protocols")
    op.drop_table("protocols")

    op.drop_index("ix_endpoints_service_id", table_name="endpoints")
    op.drop_table("endpoints")

    op.drop_index("ix_services_name", table_name="services")
    op.drop_table("services")
