from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

from accounts.cli import DEMO_USER_PASSWORD, create_super_user, seed_users
from accounts.models import AuthLoginThrottle, User
from accounts.security import hash_password, verify_password
from accounts.services import login_throttle_key, login_throttle_username_hash
from api.v1.application import create_application
from audit.models import AuditEvent
from core.database import get_session

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def login_as_super_user(
    client: httpx.AsyncClient, password: str
) -> dict[str, str]:
    """Log in as the seeded Superusuário and return bearer headers."""
    response = await client.post(
        "/api/v1/auth/token",
        data={"username": "ADMIN", "password": password},
        headers={"Origin": "http://test"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


async def test_account_authentication_and_administration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes")
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)

    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:
        session.add_all(
            [
                User(
                    username="admin",
                    password_hash=hash_password("admin"),
                    is_super_user=True,
                ),
                User(
                    username="servidor",
                    password_hash=hash_password("user-password"),
                    is_first_password_changed=True,
                ),
            ]
        )
        await session.commit()

    application = create_application()

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    application.dependency_overrides[get_session] = override_session
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=application), base_url="http://test"
    ) as client:
        unauthenticated = await client.get("/api/v1/accounts/users")
        assert unauthenticated.status_code == 401
        assert unauthenticated.headers["content-type"].startswith(
            "application/problem+json"
        )
        assert unauthenticated.json() == {
            "type": "about:blank",
            "title": "Não autenticado",
            "status": 401,
            "detail": "A sessão expirou. Entre novamente.",
        }

        user_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "servidor", "password": "user-password"},
            headers={"Origin": "http://test"},
        )
        assert user_login.status_code == 200
        user_token = user_login.json()["access_token"]
        user_headers = {"Authorization": f"Bearer {user_token}"}
        forbidden = await client.get(
            "/api/v1/accounts/users",
            headers={"Authorization": f"Bearer {user_token}"},
        )
        assert forbidden.status_code == 403
        assert forbidden.json()["detail"] == "Acesso restrito ao Superusuário."

        admin_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "ADMIN", "password": "admin"},
            headers={"Origin": "http://test"},
        )
        assert admin_login.status_code == 200
        token_response = admin_login.json()
        assert token_response["token_type"] == "bearer"
        admin_headers = {"Authorization": f"Bearer {token_response['access_token']}"}

        created = await client.post(
            "/api/v1/accounts/users",
            json={
                "username": "new-user",
                "password": "initial-password",
            },
            headers=admin_headers,
        )
        assert created.status_code == 201
        created_user = created.json()
        assert created_user["username"] == "new-user"
        assert created_user["is_super_user"] is False
        assert created_user["is_deleted"] is False
        assert created_user["must_change_password"] is True
        assert "phone_number" not in created_user
        assert "role" not in created_user
        assert "password" not in created_user
        assert "password_hash" not in created_user
        assert "is_first_password_changed" not in created_user

        second_super_user = await client.post(
            "/api/v1/accounts/users",
            json={"username": "second-admin", "password": "initial-password"},
            headers=admin_headers,
        )
        assert second_super_user.status_code == 201
        assert second_super_user.json()["is_super_user"] is False

        unknown_privilege = await client.post(
            "/api/v1/accounts/users",
            json={
                "username": "fake-super",
                "password": "password",
                "is_super_user": True,
            },
            headers=admin_headers,
        )
        assert unknown_privilege.status_code == 422

        unsupported_fields = await client.post(
            "/api/v1/accounts/users",
            json={
                "username": "unsupported-fields",
                "password": "password",
                "role": "administrator",
                "phone_number": "11999999999",
            },
            headers=admin_headers,
        )
        assert unsupported_fields.status_code == 422

        new_user_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "new-user", "password": "initial-password"},
            headers={"Origin": "http://test"},
        )
        assert new_user_login.status_code == 200
        new_user_token = new_user_login.json()["access_token"]
        new_user_headers = {"Authorization": f"Bearer {new_user_token}"}
        incomplete_profile = await client.get(
            "/api/v1/accounts/profile/me", headers=new_user_headers
        )
        assert incomplete_profile.status_code == 200
        assert incomplete_profile.json()["must_change_password"] is True
        blocked_endpoint = await client.get(
            "/api/v1/report-cards/current-period", headers=new_user_headers
        )
        assert blocked_endpoint.status_code == 403
        blocked_profile_edit = await client.patch(
            "/api/v1/accounts/profile/me",
            json={"name": "Not allowed yet"},
            headers=new_user_headers,
        )
        assert blocked_profile_edit.status_code == 403
        invalid_initial_password = await client.post(
            "/api/v1/accounts/profile/set-password",
            json={"password": "12345678", "confirmation": "12345678"},
            headers=new_user_headers,
        )
        assert invalid_initial_password.status_code == 422
        assert invalid_initial_password.headers["content-type"].startswith(
            "application/problem+json"
        )
        assert invalid_initial_password.json()["errors"] == [
            {
                "field": "password",
                "message": (
                    "Senha inválida. Verifique os requisitos e tente novamente."
                ),
            }
        ]
        mismatched_initial_password = await client.post(
            "/api/v1/accounts/profile/set-password",
            json={
                "password": "long-enough-password",
                "confirmation": "different-password",
            },
            headers=new_user_headers,
        )
        assert mismatched_initial_password.status_code == 422
        assert mismatched_initial_password.json()["errors"] == [
            {
                "field": "confirmation",
                "message": "A confirmação da senha não corresponde.",
            }
        ]
        initial_password = await client.post(
            "/api/v1/accounts/profile/set-password",
            json={"password": "123456789", "confirmation": "123456789"},
            headers=new_user_headers,
        )
        assert initial_password.status_code == 200
        assert initial_password.json()["must_change_password"] is False
        duplicate_initial_password = await client.post(
            "/api/v1/accounts/profile/set-password",
            json={"password": "another-password", "confirmation": "another-password"},
            headers=new_user_headers,
        )
        assert duplicate_initial_password.status_code == 409
        changed_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "new-user", "password": "123456789"},
            headers={"Origin": "http://test"},
        )
        assert changed_login.status_code == 200

        users = await client.get("/api/v1/accounts/users", headers=admin_headers)
        assert users.status_code == 200
        assert len(users.json()) == 4
        assert all("password_hash" not in user for user in users.json())
        assert all("role" not in user for user in users.json())

        # Deleted users retain their identity but lose authentication immediately.
        deleted = await client.delete(
            f"/api/v1/accounts/users/{created_user['id']}", headers=admin_headers
        )
        assert deleted.status_code == 200
        assert deleted.json()["is_deleted"] is True
        duplicate_deleted_username = await client.post(
            "/api/v1/accounts/users",
            json={"username": "new-user", "password": "another-password"},
            headers=admin_headers,
        )
        assert duplicate_deleted_username.status_code == 409
        assert duplicate_deleted_username.json()["errors"] == [
            {
                "field": "username",
                "message": "Este username já está em uso.",
            }
        ]
        deleted_user_access = await client.get(
            "/api/v1/accounts/users",
            headers={"Authorization": f"Bearer {new_user_token}"},
        )
        assert deleted_user_access.status_code == 401
        repeated_delete = await client.delete(
            f"/api/v1/accounts/users/{created_user['id']}", headers=admin_headers
        )
        assert repeated_delete.status_code == 200
        assert repeated_delete.json()["is_deleted"] is True
        users_after_delete = await client.get(
            "/api/v1/accounts/users", headers=admin_headers
        )
        assert all(
            user["id"] != created_user["id"] for user in users_after_delete.json()
        )
        users_including_deleted = await client.get(
            "/api/v1/accounts/users?include_deleted=true", headers=admin_headers
        )
        assert any(
            user["id"] == created_user["id"] and user["is_deleted"]
            for user in users_including_deleted.json()
        )
        deleted_by_id = await client.get(
            f"/api/v1/accounts/users/{created_user['id']}", headers=admin_headers
        )
        assert deleted_by_id.status_code == 200
        assert deleted_by_id.json()["is_deleted"] is True
        blocked_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "new-user", "password": "initial-password"},
            headers={"Origin": "http://test"},
        )
        assert blocked_login.status_code == 401

        reactivated = await client.post(
            f"/api/v1/accounts/users/{created_user['id']}/reactivate",
            headers=admin_headers,
        )
        assert reactivated.status_code == 200
        assert reactivated.json()["is_deleted"] is False
        repeated_reactivation = await client.post(
            f"/api/v1/accounts/users/{created_user['id']}/reactivate",
            headers=admin_headers,
        )
        assert repeated_reactivation.status_code == 200
        assert repeated_reactivation.json()["is_deleted"] is False
        assert (
            await client.post(
                "/api/v1/auth/token",
                data={"username": "new-user", "password": "123456789"},
                headers={"Origin": "http://test"},
            )
        ).status_code == 200

        cannot_delete_super_user = await client.delete(
            "/api/v1/accounts/users/1", headers=admin_headers
        )
        assert cannot_delete_super_user.status_code == 409
        cannot_deactivate_super_user = await client.delete(
            "/api/v1/accounts/users/1", headers=admin_headers
        )
        assert cannot_deactivate_super_user.status_code == 409
        cannot_delete_super_user_permanently = await client.delete(
            "/api/v1/accounts/users/1/permanent", headers=admin_headers
        )
        assert cannot_delete_super_user_permanently.status_code == 409

        protected_update = await client.patch(
            "/api/v1/accounts/users/1",
            json={"username": "renamed-admin"},
            headers=admin_headers,
        )
        assert protected_update.status_code == 409

        password_update = await client.patch(
            "/api/v1/accounts/users/1",
            json={"password": "new-super-secret"},
            headers=admin_headers,
        )
        assert password_update.status_code == 200
        assert "password_hash" not in password_update.json()

        revoked_session = await client.get(
            "/api/v1/accounts/users", headers=admin_headers
        )
        assert revoked_session.status_code == 401

        admin_headers = await login_as_super_user(client, "new-super-secret")

        own_profile = await client.get(
            "/api/v1/accounts/profile/me", headers=user_headers
        )
        assert own_profile.status_code == 200
        changed_profile = await client.patch(
            "/api/v1/accounts/profile/me",
            json={
                "name": "Usuário Exemplo",
                "username": "servidor-renamed",
            },
            headers=user_headers,
        )
        assert changed_profile.status_code == 200
        assert changed_profile.json()["name"] == "Usuário Exemplo"
        assert changed_profile.json()["username"] == "servidor-renamed"
        assert "phone_number" not in changed_profile.json()
        removed_profile_phone = await client.patch(
            "/api/v1/accounts/profile/me",
            json={"phone_number": "33998605771"},
            headers=user_headers,
        )
        assert removed_profile_phone.status_code == 422

        admin_updates_other_profile = await client.patch(
            f"/api/v1/accounts/users/{created_user['id']}",
            json={"name": "Nome ajustado pelo Superusuário"},
            headers=admin_headers,
        )
        assert admin_updates_other_profile.status_code == 200
        assert (
            admin_updates_other_profile.json()["name"]
            == "Nome ajustado pelo Superusuário"
        )
        reset_other_password = await client.patch(
            f"/api/v1/accounts/users/{created_user['id']}",
            json={"password": "temporary-again"},
            headers=admin_headers,
        )
        assert reset_other_password.status_code == 200
        assert reset_other_password.json()["must_change_password"] is True
        reset_user_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "new-user", "password": "temporary-again"},
            headers={"Origin": "http://test"},
        )
        assert reset_user_login.status_code == 200
        reset_user_headers = {
            "Authorization": f"Bearer {reset_user_login.json()['access_token']}"
        }
        reset_user_profile = await client.get(
            "/api/v1/accounts/profile/me", headers=reset_user_headers
        )
        assert reset_user_profile.json()["must_change_password"] is True
        assert (
            await client.post(
                "/api/v1/accounts/profile/set-password",
                json={
                    "password": "final-own-password",
                    "confirmation": "final-own-password",
                },
                headers=reset_user_headers,
            )
        ).status_code == 200

        changed_password = await client.post(
            "/api/v1/accounts/profile/change-password",
            json={
                "current_password": "user-password",
                "new_password": "updated-user-password",
                "confirmation": "updated-user-password",
            },
            headers=user_headers,
        )
        assert changed_password.status_code == 200
        invalid_old_password = await client.post(
            "/api/v1/accounts/profile/change-password",
            json={
                "current_password": "incorrect",
                "new_password": "another-user-password",
                "confirmation": "another-user-password",
            },
            headers=user_headers,
        )
        assert invalid_old_password.status_code == 400
        short_password = await client.post(
            "/api/v1/accounts/profile/change-password",
            json={
                "current_password": "updated-user-password",
                "new_password": "short",
                "confirmation": "short",
            },
            headers=user_headers,
        )
        assert short_password.status_code == 422

        initial_password_change = await client.post(
            "/api/v1/accounts/profile/change-password",
            json={
                "current_password": None,
                "new_password": "now-initial-password-set",
                "confirmation": "now-initial-password-set",
            },
            headers=reset_user_headers,
        )
        assert initial_password_change.status_code == 422
        assert initial_password_change.json()["errors"] == [
            {
                "field": "current_password",
                "message": "Senha atual inválida.",
            }
        ]
        initial_password_change = await client.post(
            "/api/v1/accounts/profile/change-password",
            json={
                "current_password": "final-own-password",
                "new_password": "now-initial-password-set",
                "confirmation": "now-initial-password-set",
            },
            headers=reset_user_headers,
        )
        assert initial_password_change.status_code == 200
        assert initial_password_change.json()["must_change_password"] is False

        clear_profile_name = await client.patch(
            "/api/v1/accounts/profile/me",
            json={"name": None},
            headers=user_headers,
        )
        assert clear_profile_name.status_code == 200
        assert clear_profile_name.json()["name"] is None

        super_user_profile_update = await client.patch(
            "/api/v1/accounts/profile/me",
            json={"name": "Nome do Superusuário"},
            headers=admin_headers,
        )
        assert super_user_profile_update.status_code == 200
        assert super_user_profile_update.json()["name"] == "Nome do Superusuário"

        protected_username_update = await client.patch(
            "/api/v1/accounts/profile/me",
            json={"username": "renamed-admin"},
            headers=admin_headers,
        )
        assert protected_username_update.status_code == 409

        duplicate_username = await client.post(
            "/api/v1/accounts/users",
            json={"username": "ADMIN", "password": "another-password"},
            headers=admin_headers,
        )
        assert duplicate_username.status_code == 409

        unsupported_role_update = await client.patch(
            f"/api/v1/accounts/users/{created_user['id']}",
            json={"role": "administrator"},
            headers=admin_headers,
        )
        assert unsupported_role_update.status_code == 422

        session_login = await client.post(
            "/api/v1/auth/token?remember_me=true",
            data={
                "username": "servidor-renamed",
                "password": "updated-user-password",
            },
            headers={"Origin": "http://test"},
        )
        assert session_login.status_code == 200
        assert "httponly" in session_login.headers["set-cookie"].lower()
        cookie_header = session_login.headers["set-cookie"].lower()
        max_age = int(cookie_header.split("max-age=", 1)[1].split(";", 1)[0])
        assert 0 < max_age <= 24 * 60 * 60
        session_token = session_login.json()["access_token"]
        old_refresh_token = client.cookies.get("boletim_refresh")
        assert old_refresh_token is not None
        rotated = await client.post(
            "/api/v1/auth/refresh", headers={"Origin": "http://test"}
        )
        assert rotated.status_code == 200
        assert client.cookies.get("boletim_refresh") != old_refresh_token
        assert session_token
        assert (
            await client.post(
                "/api/v1/auth/refresh",
                cookies={"boletim_refresh": old_refresh_token},
                headers={"Origin": "http://test"},
            )
        ).status_code == 401
        assert (
            await client.get(
                "/api/v1/accounts/profile/me",
                headers={"Authorization": f"Bearer {session_token}"},
            )
        ).status_code == 200
        revoked = await client.post(
            "/api/v1/auth/logout", headers={"Origin": "http://test"}
        )
        assert revoked.status_code == 204
        assert (
            await client.get(
                "/api/v1/accounts/profile/me",
                headers={"Authorization": f"Bearer {rotated.json()['access_token']}"},
            )
        ).status_code == 401

        temporary_login = await client.post(
            "/api/v1/auth/token",
            data={
                "username": "servidor-renamed",
                "password": "updated-user-password",
            },
            headers={"Origin": "http://test"},
        )
        assert temporary_login.status_code == 200
        assert "max-age" not in temporary_login.headers.get("set-cookie", "").lower()

        throwaway = await client.post(
            "/api/v1/accounts/users",
            json={"username": "temporary-account", "password": "temporary-password"},
            headers=admin_headers,
        )
        assert throwaway.status_code == 201
        permanently_deleted = await client.delete(
            f"/api/v1/accounts/users/{throwaway.json()['id']}/permanent",
            headers=admin_headers,
        )
        assert permanently_deleted.status_code == 204
        async with session_factory() as session:
            assert await session.get(User, throwaway.json()["id"]) is None
            events = list(await session.scalars(select(AuditEvent).order_by("id")))
        actions = [event.action for event in events]
        assert actions.count("account.create") == 5
        assert actions.count("account.update") == 2
        assert actions.count("account.password_reset") == 2
        assert actions.count("account.deactivate") == 4
        assert actions.count("account.reactivate") == 2
        assert actions.count("account.delete") == 2
        assert not any(action.startswith("auth.") for action in actions)
        assert all(event.actor_username == "admin" for event in events)
        assert all("password" not in event.event_metadata for event in events)
        assert all("token" not in event.event_metadata for event in events)
        deleted_account_event = next(
            event
            for event in events
            if event.action == "account.delete" and event.result == "success"
        )
        assert deleted_account_event.target_label == "temporary-account"
        assert deleted_account_event.target_id == str(throwaway.json()["id"])

    await engine.dispose()


async def test_create_super_user_is_one_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database_path = tmp_path / "accounts.sqlite"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{database_path}")
    engine = create_async_engine(f"sqlite+aiosqlite:///{database_path}")
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    await engine.dispose()

    await create_super_user()

    engine = create_async_engine(f"sqlite+aiosqlite:///{database_path}")
    async with AsyncSession(engine) as session:
        user = await session.get(User, 1)
        assert user is not None
        assert user.username == "admin"
        assert user.is_super_user is True
        assert user.is_first_password_changed is True
    await engine.dispose()

    with pytest.raises(SystemExit, match="super-user already exists"):
        await create_super_user()


async def test_seed_users_is_repeatable_and_preserves_existing_accounts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database_path = tmp_path / "users.sqlite"
    database_url = f"sqlite+aiosqlite:///{database_path}"
    monkeypatch.setenv("DATABASE_URL", database_url)
    engine = create_async_engine(database_url)
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    await engine.dispose()

    await seed_users()

    engine = create_async_engine(database_url)
    async with AsyncSession(engine, expire_on_commit=False) as session:
        users = list(await session.scalars(select(User).order_by(User.username)))
        assert len(users) == 10
        users_by_username = {user.username: user for user in users}
        for number in range(1, 11):
            user = users_by_username[f"usuario{number}"]
            assert user.name == f"Usuário {number}"
            assert user.username == f"usuario{number}"
            assert user.is_super_user is False
            assert user.is_first_password_changed is (number <= 5)
            assert verify_password(DEMO_USER_PASSWORD, user.password_hash)

        existing = next(user for user in users if user.username == "usuario1")
        existing.name = "Keep this existing name"
        existing.is_deleted = True
        await session.commit()
    await engine.dispose()

    await seed_users()

    engine = create_async_engine(database_url)
    async with AsyncSession(engine) as session:
        users = list(await session.scalars(select(User).order_by(User.username)))
        assert len(users) == 10
        existing = next(user for user in users if user.username == "usuario1")
        assert existing.name == "Keep this existing name"
        assert existing.is_deleted is True
    await engine.dispose()


@asynccontextmanager
async def _account_test_app(
    monkeypatch: pytest.MonkeyPatch, users: list[User]
) -> AsyncIterator[tuple[async_sessionmaker[AsyncSession], httpx.AsyncClient]]:
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-bytes")
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)
    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with session_factory() as session:
        session.add_all(users)
        await session.commit()
    application = create_application()

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session

    application.dependency_overrides[get_session] = override_session
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=application), base_url="http://test"
    ) as client:
        yield session_factory, client
    await engine.dispose()


async def _seed_login_throttle(
    session_factory: async_sessionmaker[AsyncSession], username: str, client_ip: str
) -> None:
    now = datetime.now(UTC)
    async with session_factory() as session:
        session.add(
            AuthLoginThrottle(
                key_hash=login_throttle_key(username, client_ip),
                username_hash=login_throttle_username_hash(username),
                failed_attempts=5,
                window_started_at=now,
                blocked_until=now + timedelta(minutes=15),
            )
        )
        await session.commit()


async def _throttled_username_hashes(
    session_factory: async_sessionmaker[AsyncSession],
) -> set[str]:
    throttle = cast(Any, AuthLoginThrottle)
    async with session_factory() as session:
        return set(await session.scalars(select(throttle.username_hash)))


async def test_password_reset_discards_login_lockout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    admin = User(
        username="admin",
        password_hash=hash_password("admin-password"),
        is_super_user=True,
    )
    user = User(
        username="servidor",
        password_hash=hash_password("user-password"),
        is_first_password_changed=True,
    )
    other_user = User(
        username="other-user",
        password_hash=hash_password("other-password"),
        is_first_password_changed=True,
    )

    async with _account_test_app(monkeypatch, [admin, user, other_user]) as (
        session_factory,
        client,
    ):
        admin_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "admin", "password": "admin-password"},
            headers={"Origin": "http://test"},
        )
        assert admin_login.status_code == 200
        admin_headers = {
            "Authorization": f"Bearer {admin_login.json()['access_token']}"
        }

        user_attempts = []
        for _ in range(5):
            user_attempts.append(
                await client.post(
                    "/api/v1/auth/token",
                    data={"username": "servidor", "password": "wrong-password"},
                    headers={"Origin": "http://test"},
                )
            )
        assert user_attempts[-1].status_code == 429

        other_attempts = []
        for _ in range(5):
            other_attempts.append(
                await client.post(
                    "/api/v1/auth/token",
                    data={"username": "other-user", "password": "wrong-password"},
                    headers={"Origin": "http://test"},
                )
            )
        assert other_attempts[-1].status_code == 429

        still_blocked = await client.post(
            "/api/v1/auth/token",
            data={"username": "servidor", "password": "user-password"},
            headers={"Origin": "http://test"},
        )
        assert still_blocked.status_code == 429

        reset = await client.patch(
            f"/api/v1/accounts/users/{user.id}",
            json={"password": "user-password-2"},
            headers=admin_headers,
        )
        assert reset.status_code == 200

        throttled = await _throttled_username_hashes(session_factory)
        assert login_throttle_username_hash("servidor") not in throttled
        assert login_throttle_username_hash("other-user") in throttled

        unlocked_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "servidor", "password": "user-password-2"},
            headers={"Origin": "http://test"},
        )
        assert unlocked_login.status_code == 200

        other_still_blocked = await client.post(
            "/api/v1/auth/token",
            data={"username": "other-user", "password": "other-password"},
            headers={"Origin": "http://test"},
        )
        assert other_still_blocked.status_code == 429


async def test_self_service_password_changes_discard_login_lockouts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = User(
        username="servidor",
        password_hash=hash_password("user-password"),
        is_first_password_changed=True,
    )
    initial_password_user = User(
        username="initial-password-user",
        password_hash=hash_password("other-password"),
        is_first_password_changed=False,
    )
    bystander = User(
        username="bystander",
        password_hash=hash_password("bystander-password"),
        is_first_password_changed=True,
    )

    async with _account_test_app(
        monkeypatch, [user, initial_password_user, bystander]
    ) as (session_factory, client):
        user_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "servidor", "password": "user-password"},
            headers={"Origin": "http://test"},
        )
        assert user_login.status_code == 200
        user_headers = {"Authorization": f"Bearer {user_login.json()['access_token']}"}
        initial_login = await client.post(
            "/api/v1/auth/token",
            data={"username": "initial-password-user", "password": "other-password"},
            headers={"Origin": "http://test"},
        )
        assert initial_login.status_code == 200
        initial_headers = {
            "Authorization": f"Bearer {initial_login.json()['access_token']}"
        }

        for client_ip in ("203.0.113.10", "203.0.113.11"):
            await _seed_login_throttle(session_factory, "servidor", client_ip)
        await _seed_login_throttle(
            session_factory, "initial-password-user", "203.0.113.20"
        )
        await _seed_login_throttle(session_factory, "bystander", "203.0.113.30")

        changed = await client.post(
            "/api/v1/accounts/profile/change-password",
            json={
                "current_password": "user-password",
                "new_password": "user-password-2",
                "confirmation": "user-password-2",
            },
            headers=user_headers,
        )
        assert changed.status_code == 200

        throttled = await _throttled_username_hashes(session_factory)
        assert login_throttle_username_hash("servidor") not in throttled
        assert login_throttle_username_hash("initial-password-user") in throttled
        assert login_throttle_username_hash("bystander") in throttled

        initial_password_set = await client.post(
            "/api/v1/accounts/profile/set-password",
            json={
                "password": "other-password-2",
                "confirmation": "other-password-2",
            },
            headers=initial_headers,
        )
        assert initial_password_set.status_code == 200

        throttled = await _throttled_username_hashes(session_factory)
        assert login_throttle_username_hash("initial-password-user") not in throttled
        assert login_throttle_username_hash("bystander") in throttled
