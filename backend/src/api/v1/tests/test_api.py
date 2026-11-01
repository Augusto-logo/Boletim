import pytest
from django.contrib.auth import get_user_model
from fastapi.testclient import TestClient

from api.v1.app import app


@pytest.fixture
def api_client(db):
    return TestClient(app, base_url="https://testserver")


def authenticate(client, username, password):
    csrf = client.get("/api/v1/auth/csrf").json()["csrfToken"]
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
        headers={"X-CSRFToken": csrf},
    )
    assert response.status_code == 200, response.text
    return csrf


def create_administrator():
    return get_user_model().objects.create_superuser(
        username="admin",
        password="Administrator-Password-42!",
        must_change_password=False,
    )


@pytest.mark.django_db(transaction=True)
def test_api_health(api_client):
    response = api_client.get("/health/")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "api",
        "database": "ok",
    }


@pytest.mark.django_db(transaction=True)
def test_swagger_docs_use_api_paths_and_add_csrf_header(api_client):
    docs = api_client.get("/api/docs")
    schema = api_client.get("/api/openapi.json")

    assert docs.status_code == 200
    assert "/api/openapi.json" in docs.text
    assert "SwaggerUIBundle({\n    requestInterceptor: async (request)" in docs.text
    assert 'request.headers["X-CSRFToken"] = csrfToken' in docs.text
    assert schema.status_code == 200
    assert "/api/v1/auth/login" in schema.json()["paths"]
    assert api_client.get("/docs").status_code == 404


@pytest.mark.django_db(transaction=True)
def test_mutation_requires_csrf(api_client):
    response = api_client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin-password"},
    )
    assert response.status_code == 403


@pytest.mark.django_db(transaction=True)
def test_session_login_and_current_user(api_client):
    user_model = get_user_model()
    user_model.objects.create_superuser(
        username="admin",
        password="admin-password",
        must_change_password=False,
    )

    csrf = api_client.get("/api/v1/auth/csrf")
    token = csrf.json()["csrfToken"]
    from django.middleware.csrf import _does_token_match

    assert _does_token_match(token, api_client.cookies.get("csrftoken"))
    assert csrf.headers["set-cookie"].lower().find("httponly") != -1
    response = api_client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "admin-password"},
        headers={"X-CSRFToken": token},
    )
    assert response.status_code == 200, response.text
    assert response.json()["username"] == "admin"
    assert api_client.get("/api/v1/auth/me").json()["role"] == "administrator"


@pytest.mark.django_db(transaction=True)
def test_professor_cannot_access_administrator_api(api_client):
    user_model = get_user_model()
    user_model.objects.create_superuser(
        username="admin",
        password="admin-password",
        must_change_password=False,
    )
    user_model.objects.create_user(
        username="teacher",
        password="teacher-password",
        display_name="Professor",
        whatsapp_number="31999991111",
        must_change_password=False,
    )
    csrf = api_client.get("/api/v1/auth/csrf").json()["csrfToken"]
    login = api_client.post(
        "/api/v1/auth/login",
        json={"username": "teacher", "password": "teacher-password"},
        headers={"X-CSRFToken": csrf},
    )
    assert login.status_code == 200, login.text
    response = api_client.get("/api/v1/admin/professors")
    assert response.status_code == 403


@pytest.mark.django_db(transaction=True)
def test_administrator_can_create_update_and_deactivate_professor(api_client):
    from core.accounts.models import AuditEvent, User

    create_administrator()
    csrf = authenticate(api_client, "admin", "Administrator-Password-42!")

    created = api_client.post(
        "/api/v1/admin/professors",
        json={
            "username": "Teacher.One",
            "display_name": "Teacher One",
            "whatsapp_number": "31999991111",
            "password": "Temporary-Teacher-42!",
        },
        headers={"X-CSRFToken": csrf},
    )
    assert created.status_code == 201, created.text
    professor_id = created.json()["id"]
    professor = User.objects.get(pk=professor_id)
    assert professor.username == "teacher.one"
    assert professor.whatsapp_number == "+5531999991111"
    assert professor.must_change_password is True

    updated = api_client.put(
        f"/api/v1/admin/professors/{professor_id}",
        json={
            "username": "teacher.one",
            "display_name": "Teacher Updated",
            "whatsapp_number": "31999992222",
            "is_active": False,
        },
        headers={"X-CSRFToken": csrf},
    )
    assert updated.status_code == 200, updated.text
    professor.refresh_from_db()
    assert professor.display_name == "Teacher Updated"
    assert professor.whatsapp_number == "+5531999992222"
    assert professor.is_active is False
    assert AuditEvent.objects.filter(
        actor__username="admin",
        action="deactivate_professor",
        entity_id=str(professor_id),
    ).exists()


@pytest.mark.django_db(transaction=True)
def test_deactivation_revokes_professor_session(api_client):
    from core.accounts.models import User

    create_administrator()
    professor = User.objects.create_user(
        username="teacher",
        password="Teacher-Password-42!",
        display_name="Teacher",
        whatsapp_number="31999991111",
        must_change_password=False,
    )
    teacher_client = TestClient(app, base_url="https://testserver")
    authenticate(teacher_client, "teacher", "Teacher-Password-42!")
    assert teacher_client.get("/api/v1/auth/me").status_code == 200

    csrf = authenticate(api_client, "admin", "Administrator-Password-42!")
    response = api_client.put(
        f"/api/v1/admin/professors/{professor.pk}",
        json={
            "username": "teacher",
            "display_name": "Teacher",
            "whatsapp_number": "31999991111",
            "is_active": False,
        },
        headers={"X-CSRFToken": csrf},
    )
    assert response.status_code == 200, response.text
    assert teacher_client.get("/api/v1/auth/me").status_code == 401


@pytest.mark.django_db(transaction=True)
def test_password_reset_revokes_session_and_requires_new_password(api_client):
    from core.accounts.models import User

    create_administrator()
    professor = User.objects.create_user(
        username="teacher",
        password="Teacher-Password-42!",
        display_name="Teacher",
        whatsapp_number="31999991111",
        must_change_password=False,
    )
    teacher_client = TestClient(app, base_url="https://testserver")
    authenticate(teacher_client, "teacher", "Teacher-Password-42!")
    assert teacher_client.get("/api/v1/auth/me").status_code == 200

    csrf = authenticate(api_client, "admin", "Administrator-Password-42!")
    response = api_client.post(
        f"/api/v1/admin/professors/{professor.pk}/password",
        json={"password": "New-Temporary-Password-42!"},
        headers={"X-CSRFToken": csrf},
    )
    assert response.status_code == 204, response.text
    assert teacher_client.get("/api/v1/auth/me").status_code == 401

    authenticate(teacher_client, "teacher", "New-Temporary-Password-42!")
    assert teacher_client.get("/api/v1/auth/me").status_code == 403
    new_csrf = teacher_client.get("/api/v1/auth/csrf").json()["csrfToken"]
    changed = teacher_client.post(
        "/api/v1/auth/password",
        json={"new_password": "Teacher-Changed-Password-43!"},
        headers={"X-CSRFToken": new_csrf},
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["must_change_password"] is False
    assert teacher_client.get("/api/v1/auth/me").status_code == 200


@pytest.mark.django_db(transaction=True)
def test_admin_requires_csrf_and_professors_cannot_enter_admin(api_client):
    from django.test import Client

    from core.accounts.models import User

    administrator = create_administrator()
    professor = User.objects.create_user(
        username="teacher",
        password="Teacher-Password-42!",
        display_name="Teacher",
        whatsapp_number="31999991111",
        must_change_password=False,
    )
    django_client = Client(enforce_csrf_checks=True)
    login_page = django_client.get("/core/admin/login/")
    assert login_page.status_code == 200
    assert django_client.cookies.get("csrftoken")
    rejected = django_client.post(
        "/core/admin/login/",
        {"username": "admin", "password": "wrong-password"},
    )
    assert rejected.status_code == 403

    django_client.force_login(administrator)
    assert django_client.get("/core/admin/").status_code == 200
    django_client.force_login(professor)
    assert django_client.get("/core/admin/").status_code == 302
