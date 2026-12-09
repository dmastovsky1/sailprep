"""Database migrations. `python -m sailprep_api.migrate` upgrades to the latest schema.

To add one: edit tables.py, then
`alembic -c apps/api/alembic.ini revision --autogenerate -m "what changed"`.
"""

from pathlib import Path

from alembic import command
from alembic.config import Config

from .config import get_settings


def alembic_config(database_url: str | None = None) -> Config:
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    url = database_url or get_settings().database_url
    cfg.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return cfg


def upgrade(database_url: str | None = None) -> None:
    command.upgrade(alembic_config(database_url), "head")


if __name__ == "__main__":
    upgrade()
