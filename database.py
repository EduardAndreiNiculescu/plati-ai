"""
Engine + sesiune async (SQLModel peste SQLAlchemy) pentru PostgreSQL.
"""
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlmodel import SQLModel
from sqlmodel.ext.asyncio.session import AsyncSession

from config import settings

engine = create_async_engine(settings.database_url, echo=False, future=True)

# expire_on_commit=False: fără asta, accesarea atributelor unui obiect după commit()
# declanșează un refresh lazy sincron, care crapă în context async (MissingGreenlet).
async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db() -> None:
    """Creează tabelele dacă nu există. Pentru producție, migrează cu Alembic."""
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        yield session
