"""Command-line operations for initial account provisioning."""

import argparse
import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from accounts.models import AccountRole, User
from accounts.security import hash_password
from core.database import get_database_url


async def create_super_user() -> None:
    engine = create_async_engine(get_database_url())
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    try:
        async with session_factory() as session:
            result = await session.execute(
                text("SELECT id FROM users WHERE is_super_user = TRUE LIMIT 1")
            )
            has_super_user = result.scalar_one_or_none()
            if has_super_user:
                raise SystemExit(
                    "A super-user already exists; refusing to create another."
                )
            session.add(
                User(
                    username="admin",
                    password_hash=hash_password("admin"),
                    role=AccountRole.ADMINISTRATOR.value,
                    is_super_user=True,
                    is_first_password_changed=True,
                )
            )
            await session.commit()
    finally:
        await engine.dispose()
    print("Super-user created.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["create-super-user"])
    parser.parse_args()
    asyncio.run(create_super_user())


if __name__ == "__main__":
    main()
