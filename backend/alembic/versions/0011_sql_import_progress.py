"""Add real progress tracking and error reference columns to sql_import_batches."""
from alembic import op
import sqlalchemy as sa

revision = "0011_sql_import_progress"
down_revision = "0010_sql_import_staging"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "sql_import_batches" not in set(inspector.get_table_names()):
        return

    existing_cols = {col["name"] for col in inspector.get_columns("sql_import_batches")}

    additions = [
        ("progress_stage", sa.Column("progress_stage", sa.String(length=40), nullable=False, server_default="completed")),
        ("progress_percent", sa.Column("progress_percent", sa.Integer(), nullable=False, server_default="100")),
        ("processed_rows", sa.Column("processed_rows", sa.Integer(), nullable=False, server_default="0")),
        ("progress_message", sa.Column("progress_message", sa.String(length=255), nullable=True)),
        ("error_code", sa.Column("error_code", sa.String(length=64), nullable=True)),
        ("error_message", sa.Column("error_message", sa.Text(), nullable=True)),
        ("error_ref_id", sa.Column("error_ref_id", sa.String(length=32), nullable=True)),
        ("processing_started_at", sa.Column("processing_started_at", sa.DateTime(timezone=True), nullable=True)),
        ("processing_finished_at", sa.Column("processing_finished_at", sa.DateTime(timezone=True), nullable=True)),
    ]
    for name, column in additions:
        if name not in existing_cols:
            op.add_column("sql_import_batches", column)

    # Update check constraint to include queued, processing, and failed states safely
    op.execute(sa.text("ALTER TABLE sql_import_batches DROP CONSTRAINT IF EXISTS ck_sql_import_batch_status"))
    op.create_check_constraint(
        "ck_sql_import_batch_status",
        "sql_import_batches",
        "status IN ('queued', 'processing', 'uploaded', 'validated', 'completed', 'completed_with_issues', 'cancelled', 'failed')",
    )


def downgrade() -> None:
    op.execute(sa.text("ALTER TABLE sql_import_batches DROP CONSTRAINT IF EXISTS ck_sql_import_batch_status"))
    op.create_check_constraint(
        "ck_sql_import_batch_status",
        "sql_import_batches",
        "status IN ('uploaded', 'validated', 'completed', 'completed_with_issues', 'cancelled')",
    )
    for col in (
        "processing_finished_at",
        "processing_started_at",
        "error_ref_id",
        "error_message",
        "error_code",
        "progress_message",
        "processed_rows",
        "progress_percent",
        "progress_stage",
    ):
        op.drop_column("sql_import_batches", col)
