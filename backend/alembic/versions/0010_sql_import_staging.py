"""Create staging tables for Wave 3 Web SQL Import & Staging workflow."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0010_sql_import_staging"
down_revision = "0009_legacy_field_fidelity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())

    if "sql_import_batches" not in tables:
        op.create_table(
            "sql_import_batches",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("filename", sa.String(length=255), nullable=False),
            sa.Column("file_checksum", sa.String(length=64), nullable=False),
            sa.Column("file_size_bytes", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="uploaded"),
            sa.Column("total_rows", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("valid_rows", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("error_rows", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("duplicate_rows", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("skipped_rows", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("imported_rows", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("ignored_tables", sa.JSON(), nullable=True),
            sa.Column("table_summary", sa.JSON(), nullable=True),
            sa.Column(
                "migration_batch_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("migration_batches.id", ondelete="SET NULL", name="fk_sql_import_batch_migration_batch"),
                nullable=True,
            ),
            sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
            sa.Column("validated_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("imported_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
            sa.CheckConstraint(
                "status IN ('uploaded', 'validated', 'completed', 'completed_with_issues', 'cancelled')",
                name="ck_sql_import_batch_status",
            ),
        )
        op.create_index("ix_sql_import_batches_created_at", "sql_import_batches", ["created_at"])

    if "sql_import_staging_rows" not in tables:
        op.create_table(
            "sql_import_staging_rows",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column(
                "batch_id",
                postgresql.UUID(as_uuid=True),
                sa.ForeignKey("sql_import_batches.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("row_index", sa.Integer(), nullable=False),
            sa.Column("source_table", sa.String(length=64), nullable=False),
            sa.Column("business_key", sa.String(length=255), nullable=True),
            sa.Column("source_key_hash", sa.String(length=64), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="pending"),
            sa.Column("previous_status", sa.String(length=24), nullable=True),
            sa.Column("raw_data", sa.JSON(), nullable=False),
            sa.Column("edited_data", sa.JSON(), nullable=False),
            sa.Column("errors", sa.JSON(), nullable=False),
            sa.Column("warnings", sa.JSON(), nullable=False),
            sa.Column("duplicate_info", sa.JSON(), nullable=True),
            sa.Column("is_edited", sa.Boolean(), nullable=False, server_default="false"),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
            sa.CheckConstraint(
                "status IN ('pending', 'valid', 'error', 'duplicate', 'skipped', 'imported')",
                name="ck_sql_import_staging_row_status",
            ),
            sa.UniqueConstraint("batch_id", "row_index", name="uq_sql_import_staging_batch_row_index"),
        )
        op.create_index("ix_sql_import_staging_rows_batch_status", "sql_import_staging_rows", ["batch_id", "status"])
        op.create_index("ix_sql_import_staging_rows_batch_table", "sql_import_staging_rows", ["batch_id", "source_table"])


def downgrade() -> None:
    op.drop_table("sql_import_staging_rows")
    op.drop_table("sql_import_batches")
