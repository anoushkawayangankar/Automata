from redis import Redis
from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase

from app.config import Settings


class Base(DeclarativeBase):
    pass


class Resources:
    def __init__(self, settings: Settings):
        self.engine = create_engine(
            str(settings.database_url),
            pool_pre_ping=True,
            hide_parameters=True,
            connect_args={"connect_timeout": 3},
        )
        self.redis: Redis = Redis.from_url(
            str(settings.redis_url), socket_connect_timeout=3, socket_timeout=3
        )

    def database_ping(self) -> bool:
        with self.engine.connect() as connection:
            return connection.execute(text("SELECT 1")).scalar_one() == 1

    def redis_ping(self) -> bool:
        return bool(self.redis.ping())

    def close(self) -> None:
        self.redis.close()
        self.engine.dispose()
