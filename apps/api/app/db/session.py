from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.database import engine

async_session_maker = async_sessionmaker(engine, expire_on_commit=False)
