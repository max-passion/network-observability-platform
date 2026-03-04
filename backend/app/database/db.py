from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy import select

DATABASE_URL = "sqlite+aiosqlite:///./network_obs.db"

engine = create_async_engine(DATABASE_URL, echo=False, future=True)
AsyncSessionLocal = async_sessionmaker(bind=engine, expire_on_commit=False, class_=AsyncSession)
Base = declarative_base()


async def get_session():
    async with AsyncSessionLocal() as session:
        yield session


async def create_db_and_tables() -> None:
    from app.database.models import User
    from app.auth.jwt import hash_password

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        defaults = [
            ("admin", "admin123", "admin"),
            ("viewer", "viewer123", "viewer"),
        ]
        for username, raw_password, role in defaults:
            user = (await session.execute(select(User).where(User.username == username))).scalar_one_or_none()
            if not user:
                session.add(User(username=username, password_hash=hash_password(raw_password), role=role))
                continue
            # Migrate legacy bcrypt demo hashes to pbkdf2_sha256 to avoid bcrypt backend issues.
            if user.password_hash.startswith("$2"):
                user.password_hash = hash_password(raw_password)
                user.role = role
        await session.commit()
