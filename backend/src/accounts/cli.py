"""Command-line operations for initial account provisioning."""

import argparse
import asyncio

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from accounts.models import AccountRole, User
from accounts.security import hash_password
from core.database import get_database_url

DEMO_PROFESSOR_PASSWORD = "Teste123!"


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


async def seed_professors() -> None:
    engine = create_async_engine(get_database_url())
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    usernames = [f"professor{number}" for number in range(1, 11)]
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
                        name=f"Professor {number}",
                        username=username,
                        password_hash=hash_password(DEMO_PROFESSOR_PASSWORD),
                        role=AccountRole.PROFESSOR.value,
                        is_first_password_changed=number <= 5,
                    )
                )
                created += 1
            await session.commit()
    finally:
        await engine.dispose()
    print(f"Professors seeded: {created} created, {10 - created} already existed.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["create-super-user", "seed-professors"])
    args = parser.parse_args()
    if args.command == "create-super-user":
        asyncio.run(create_super_user())
    else:
        asyncio.run(seed_professors())


if __name__ == "__main__":
    main()
