"""Command-line operations for initial account provisioning."""

import argparse
import asyncio

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from accounts.models import User
from accounts.security import hash_password
from core.database import get_database_url

DEMO_USER_PASSWORD = "Teste123!"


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
                    is_super_user=True,
                    is_first_password_changed=True,
                )
            )
            await session.commit()
    finally:
        await engine.dispose()
    print("Super-user created.")


async def seed_users() -> None:
    engine = create_async_engine(get_database_url())
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    usernames = [f"usuario{number}" for number in range(1, 11)]
    try:
        async with session_factory() as session:
            result = await session.scalars(
                select(User).where(
                    func.lower(User.username).in_(
                        [username.lower() for username in usernames]
                    )
                )
            )
            existing_usernames = {user.username.lower() for user in result}
            created = 0
            for number, username in enumerate(usernames, start=1):
                if username.lower() in existing_usernames:
                    continue
                session.add(
                    User(
                        name=f"Usuário {number}",
                        username=username,
                        password_hash=hash_password(DEMO_USER_PASSWORD),
                        is_first_password_changed=number <= 5,
                    )
                )
                created += 1
            await session.commit()
    finally:
        await engine.dispose()
    print(f"Users seeded: {created} created, {10 - created} already existed.")


async def seed_integration_user() -> None:
    """Create the deterministic regular account used only by Compose tests."""
    engine = create_async_engine(get_database_url())
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    try:
        async with session_factory() as session:
            existing = await session.scalar(
                select(User).where(func.lower(User.username) == "integration-user")
            )
            if existing is None:
                session.add(
                    User(
                        name="Integration User",
                        username="integration-user",
                        password_hash=hash_password("UserPass123!"),
                        is_first_password_changed=True,
                    )
                )
                await session.commit()
            else:
                existing.password_hash = hash_password("UserPass123!")
                existing.is_first_password_changed = True
                existing.is_deleted = False
                await session.commit()
    finally:
        await engine.dispose()
    print("Integration user ready.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=["create-super-user", "seed-users", "seed-integration-user"],
    )
    args = parser.parse_args()
    if args.command == "create-super-user":
        asyncio.run(create_super_user())
    elif args.command == "seed-users":
        asyncio.run(seed_users())
    else:
        asyncio.run(seed_integration_user())


if __name__ == "__main__":
    main()
