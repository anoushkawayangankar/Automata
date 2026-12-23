from alembic import context
from sqlalchemy import create_engine

from app.config import get_settings
from app.ingestion import models as ingestion_models  # noqa: F401
from app.mining import models as mining_models  # noqa: F401
from app.resources import Base
from app.simulation import models  # noqa: F401

engine = create_engine(str(get_settings().database_url))
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
