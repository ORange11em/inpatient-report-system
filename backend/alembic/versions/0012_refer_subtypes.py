"""Add refer subtype columns to daily_entries for critical-case productivity tracking."""
from alembic import op
import sqlalchemy as sa

revision = "0012_refer_subtypes"
down_revision = "0011_sql_import_progress"
branch_labels = None
depends_on = None

REFER_SUBTYPE_COLUMNS = (
    "pt_send_self",
    "pt_send_ambulance",
    "pt_send_intubated",
    "nb_send_self",
    "nb_send_ambulance",
    "nb_send_intubated",
)
CHECK_NAME = "ck_daily_entry_refer_subtypes_nonnegative"
CHECK_EXPR = " AND ".join(f"{col} >= 0" for col in REFER_SUBTYPE_COLUMNS)


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "daily_entries" not in set(inspector.get_table_names()):
        return

    existing_cols = {col["name"] for col in inspector.get_columns("daily_entries")}
    for name in REFER_SUBTYPE_COLUMNS:
        if name not in existing_cols:
            op.add_column(
                "daily_entries",
                sa.Column(name, sa.Integer(), nullable=False, server_default="0"),
            )

    if bind.dialect.name == "postgresql":
        op.execute(sa.text(f"ALTER TABLE daily_entries DROP CONSTRAINT IF EXISTS {CHECK_NAME}"))
    op.create_check_constraint(CHECK_NAME, "daily_entries", CHECK_EXPR)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "daily_entries" not in set(inspector.get_table_names()):
        return

    if bind.dialect.name == "postgresql":
        op.execute(sa.text(f"ALTER TABLE daily_entries DROP CONSTRAINT IF EXISTS {CHECK_NAME}"))
    else:
        op.drop_constraint(CHECK_NAME, "daily_entries", type_="check")

    existing_cols = {col["name"] for col in inspector.get_columns("daily_entries")}
    for name in reversed(REFER_SUBTYPE_COLUMNS):
        if name in existing_cols:
            op.drop_column("daily_entries", name)
