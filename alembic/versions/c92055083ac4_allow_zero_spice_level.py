"""allow zero spice level

Revision ID: c92055083ac4
Revises: 891ef403f94f
Create Date: 2026-12-24 21:01:49.284264

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c92055083ac4'
down_revision: Union[str, Sequence[str], None] = '891ef403f94f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None



def upgrade() -> None:
    op.drop_constraint(
        "valid_spice_level",
        "dishes",
        type_="check",
    )

    op.create_check_constraint(
        "valid_spice_level",
        "dishes",
        "spice_level BETWEEN 0 AND 5",
    )


def downgrade() -> None:
    op.drop_constraint(
        "valid_spice_level",
        "dishes",
        type_="check",
    )

    op.create_check_constraint(
        "valid_spice_level",
        "dishes",
        "spice_level BETWEEN 1 AND 5",
    )

