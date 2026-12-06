"""
Alembic runs this file for every migration command (upgrade, downgrade, revision).
Its job: connect to the database and tell Alembic what our tables look like.
"""
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

import app.models  # noqa: F401  (importing registers our tables on Base.metadata)
from app.config import get_settings
from app.db import Base

config = context.config

# Use the SAME database URL as the app, from environment variables.
# "%" is doubled because the .ini parser treats "%" as a special character
# (it would break passwords that contain "%").
config.set_main_option("sqlalchemy.url", get_settings().database_url.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# The "target": what the tables SHOULD look like according to models.py.
# `alembic revision --autogenerate` compares this with the real database and
# writes a migration for the difference.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """'Offline' mode: print the SQL instead of running it (alembic upgrade --sql)."""
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Normal mode: connect to the database and apply the migrations."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,  # one-off connection; no pool needed for a script
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
