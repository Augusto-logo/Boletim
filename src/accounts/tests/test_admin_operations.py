import pytest
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.test import Client
from django.urls import reverse


@pytest.mark.django_db
def test_administrator_dashboard_lists_professors_and_links_to_create():
    user_model = get_user_model()
    user_model.objects.create_superuser(
        username="admin", password="admin-password", must_change_password=False
    )
    professor = user_model.objects.create_user(
        username="teacher-one",
        password="teacher-password",
        display_name="Teacher One",
        whatsapp_number="31999991111",
    )
    client = Client()
    assert client.login(username="admin", password="admin-password")

    response = client.get(reverse("accounts:admin_dashboard"))

    assert response.status_code == 200
    assert b"Gerenciar Professores" in response.content
    assert reverse("accounts:professor_create").encode() in response.content
    assert reverse("accounts:admin_profile").encode() in response.content
    response = client.get(reverse("accounts:professor_list"))
    assert response.status_code == 200
    assert b"Teacher One" in response.content
    assert professor.username.encode() in response.content


@pytest.mark.django_db
def test_administrator_login_redirects_to_web_operations_and_keeps_django_admin_access():
    user_model = get_user_model()
    user_model.objects.create_superuser(
        username="admin", password="admin-password", must_change_password=False
    )
    client = Client()

    response = client.post(
        reverse("accounts:login"),
        {"username": "admin", "password": "admin-password"},
    )

    assert response.status_code == 302
    assert response.url == reverse("accounts:admin_dashboard")
    assert client.get("/admin/").status_code == 200


@pytest.mark.django_db
def test_professor_and_anonymous_user_cannot_access_administrator_operations():
    user_model = get_user_model()
    user_model.objects.create_user(
        username="teacher",
        password="teacher-password",
        whatsapp_number="31999991111",
        must_change_password=False,
    )
    route = reverse("accounts:admin_dashboard")
    client = Client()

    assert client.get(route).status_code == 302
    assert client.login(username="teacher", password="teacher-password")
    response = client.get(route)
    assert response.status_code == 403


@pytest.mark.django_db
def test_administrator_can_create_professor_from_web_operations():
    admin_user = get_user_model().objects.create_superuser(
        username="admin", password="admin-password", must_change_password=False
    )
    client = Client()
    assert client.login(username="admin", password="admin-password")

    response = client.post(
        reverse("accounts:professor_create"),
        {
            "username": "Teacher.New",
            "display_name": "Teacher New",
            "whatsapp_number": "31999991111",
            "password1": "teacher-temporary-password",
            "password2": "teacher-temporary-password",
            "is_active": "on",
        },
    )

    assert response.status_code == 302
    assert response.url == reverse("accounts:professor_list")
    professor = get_user_model().objects.get(username="teacher.new")
    assert professor.role == get_user_model().Role.PROFESSOR
    assert professor.whatsapp_number == "+5531999991111"
    assert professor.must_change_password
    assert professor.check_password("teacher-temporary-password")
    from accounts.models import AuditEvent

    assert AuditEvent.objects.filter(
        action="create_professor", actor=admin_user, entity_id=str(professor.pk)
    ).exists()


@pytest.mark.django_db
def test_administrator_can_edit_and_deactivate_professor_from_web_operations():
    user_model = get_user_model()
    admin_user = user_model.objects.create_superuser(
        username="admin", password="admin-password", must_change_password=False
    )
    professor = user_model.objects.create_user(
        username="teacher",
        password="teacher-password",
        display_name="Old Name",
        whatsapp_number="31999991111",
    )
    client = Client()
    assert client.login(username="admin", password="admin-password")
    professor_client = Client()
    assert professor_client.login(username="teacher", password="teacher-password")
    professor_client.get(reverse("accounts:home"))
    original_session_key = professor_client.session.session_key

    response = client.post(
        reverse("accounts:professor_edit", args=[professor.pk]),
        {
            "username": "teacher",
            "display_name": "New Name",
            "whatsapp_number": "31999992222",
            "is_active": "on",
        },
    )
    assert response.status_code == 302
    professor.refresh_from_db()
    assert professor.display_name == "New Name"
    assert professor.whatsapp_number == "+5531999992222"

    response = client.post(
        reverse("accounts:professor_set_active", args=[professor.pk, "desativar"])
    )
    assert response.status_code == 302
    professor.refresh_from_db()
    assert not professor.is_active
    assert not professor.account_sessions.exists()
    assert not Session.objects.filter(session_key=original_session_key).exists()
    from accounts.models import AuditEvent

    assert AuditEvent.objects.filter(
        action="deactivate_professor", actor=admin_user, entity_id=str(professor.pk)
    ).exists()

    response = client.post(reverse("accounts:professor_set_active", args=[professor.pk, "ativar"]))
    assert response.status_code == 302
    professor.refresh_from_db()
    assert professor.is_active
    assert AuditEvent.objects.filter(
        action="reactivate_professor", actor=admin_user, entity_id=str(professor.pk)
    ).exists()


@pytest.mark.django_db
def test_professor_edit_cannot_clear_required_password_change():
    user_model = get_user_model()
    user_model.objects.create_superuser(
        username="admin", password="admin-password", must_change_password=False
    )
    professor = user_model.objects.create_user(
        username="teacher",
        password="temporary-password",
        display_name="Teacher",
        whatsapp_number="31999991111",
        must_change_password=True,
    )
    client = Client()
    assert client.login(username="admin", password="admin-password")

    response = client.post(
        reverse("accounts:professor_edit", args=[professor.pk]),
        {
            "username": "teacher",
            "display_name": "Teacher Updated",
            "whatsapp_number": "31999991111",
            "is_active": "on",
            "must_change_password": "",
        },
    )

    assert response.status_code == 302
    professor.refresh_from_db()
    assert professor.must_change_password


@pytest.mark.django_db
def test_administrator_can_reset_professor_password_and_invalidate_sessions():
    from accounts.models import UserSession

    user_model = get_user_model()
    admin_user = user_model.objects.create_superuser(
        username="admin", password="admin-password", must_change_password=False
    )
    professor = user_model.objects.create_user(
        username="teacher",
        password="old-password",
        whatsapp_number="31999991111",
        must_change_password=False,
    )
    UserSession.objects.create(user=professor, session_key="old-session-key")
    client = Client()
    assert client.login(username="admin", password="admin-password")

    response = client.post(
        reverse("accounts:professor_password_reset", args=[professor.pk]),
        {"password1": "new-temporary-password", "password2": "new-temporary-password"},
    )

    assert response.status_code == 302
    professor.refresh_from_db()
    assert professor.check_password("new-temporary-password")
    assert professor.must_change_password
    assert not professor.account_sessions.exists()
    from accounts.models import AuditEvent

    assert AuditEvent.objects.filter(
        action="reset_professor_password", actor=admin_user, entity_id=str(professor.pk)
    ).exists()


@pytest.mark.django_db
def test_professor_and_anonymous_user_cannot_mutate_professors():
    user_model = get_user_model()
    professor = user_model.objects.create_user(
        username="teacher",
        password="teacher-password",
        whatsapp_number="31999991111",
        must_change_password=False,
    )
    client = Client()
    route = reverse("accounts:professor_set_active", args=[professor.pk, "desativar"])
    assert client.post(route).status_code == 302
    assert client.login(username="teacher", password="teacher-password")
    assert client.post(route).status_code == 403
    professor.refresh_from_db()
    assert professor.is_active
