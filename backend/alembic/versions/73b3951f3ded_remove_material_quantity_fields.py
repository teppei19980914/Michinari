"""remove_material_quantity_fields

Revision ID: 73b3951f3ded
Revises: bb1557fb1c78
Create Date: 2026-12-18 08:20:10.760214

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '73b3951f3ded'
down_revision: Union[str, Sequence[str], None] = 'bb1557fb1c78'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
