"""Preserve the source dates and full legacy announcement titles."""
from alembic import op
import sqlalchemy as sa

revision = "0009_legacy_field_fidelity"
down_revision = "0008_user_and_ward_names"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    # The initial revision builds from live metadata, so fresh databases can already have these columns.
    if "legacy_updated_at" not in {col["name"] for col in inspector.get_columns("daily_entries")}:
        op.add_column("daily_entries", sa.Column("legacy_updated_at", sa.DateTime(timezone=True), nullable=True))
    if "legacy_service_date" not in {col["name"] for col in inspector.get_columns("readmission_monthly")}:
        op.add_column("readmission_monthly", sa.Column("legacy_service_date", sa.Date(), nullable=True))
    op.alter_column("announcements", "title", existing_type=sa.String(240), type_=sa.String(255))


def downgrade() -> None:
    bind = op.get_bind()
    bind.execute(sa.text("LOCK TABLE announcements, daily_entries, readmission_monthly IN ACCESS EXCLUSIVE MODE"))
    would_lose_data = bind.scalar(sa.text(
        "SELECT EXISTS (SELECT 1 FROM announcements WHERE char_length(title) > 240)"
        " OR EXISTS (SELECT 1 FROM daily_entries WHERE legacy_updated_at IS NOT NULL)"
        " OR EXISTS (SELECT 1 FROM readmission_monthly WHERE legacy_service_date IS NOT NULL)"
    ))
    if would_lose_data:
        raise RuntimeError("Downgrade would lose legacy source dates or long titles; restore a reviewed pre-upgrade snapshot.")
    op.alter_column("announcements", "title", existing_type=sa.String(255), type_=sa.String(240))
    op.drop_column("readmission_monthly", "legacy_service_date")
    op.drop_column("daily_entries", "legacy_updated_at")
