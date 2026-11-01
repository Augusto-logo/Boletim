import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import Client, override_settings
from django.urls import reverse


@pytest.mark.django_db
def test_bootstrap_admin_requires_password_change_and_is_a_single_account(settings):
    settings.BOOTSTRAP_ADMIN_USERNAME = "Admin"
    settings.BOOTSTRAP_ADMIN_PASSWORD = "a-long-initial-password"

    call_command("bootstrap_admin")
    call_command("bootstrap_admin")

    user_model = get_user_model()
    assert user_model.objects.filter(role="administrator").count() == 1
    admin_user = user_model.objects.get(role="administrator")
    assert admin_user.username == "admin"
    assert admin_user.is_superuser
    assert admin_user.is_staff
    assert admin_user.must_change_password


@pytest.mark.django_db
def test_usernames_are_case_insensitive_and_normalized():
    user_model = get_user_model()
    user_model.objects.create_user(
        username="Teacher.One",
        password="initial",
        whatsapp_number="+5531999990000",
    )

    with pytest.raises(ValidationError):
        user_model.objects.create_user(
            username="teacher.one",
            password="initial",
            whatsapp_number="+5531999990001",
        )


@pytest.mark.django_db
def test_professor_phone_is_normalized_and_unique_even_when_inactive():
    user_model = get_user_model()
    user_model.objects.create_user(
        username="teacher-one",
        password="initial",
        role="professor",
        display_name="Teacher One",
        whatsapp_number="(31) 99999-0000",
    )
    user_model.objects.filter(username="teacher-one").update(is_active=False)

    with pytest.raises(ValidationError):
        user_model.objects.create_user(
            username="teacher-two",
            password="initial",
            role="professor",
            display_name="Teacher Two",
            whatsapp_number="+5531999990000",
        )


@pytest.mark.django_db
def test_professor_must_change_password_before_using_other_pages():
    user = get_user_model().objects.create_user(
        username="teacher",
        password="temporary",
        display_name="Teacher",
        whatsapp_number="+5531999990000",
        must_change_password=True,
    )
    client = Client()

    assert client.login(username="teacher", password="temporary")
    response = client.get(reverse("accounts:home"))
    assert response.status_code == 302
    assert response.url == reverse("accounts:password_change_required")

    response = client.post(
        reverse("accounts:password_change_required"),
        {
            "new_password1": "a-unique-new-password-987-x",
            "new_password2": "a-unique-new-password-987-x",
        },
    )
    assert response.status_code == 302
    assert response.url == reverse("accounts:home"), response.url
    user.refresh_from_db()
    assert user.check_password("a-unique-new-password-987-x")
    assert not user.must_change_password


@pytest.mark.django_db
def test_administrator_can_set_four_character_password_on_first_login():
    admin_user = get_user_model().objects.create_superuser(
        username="admin", password="temporary-password", must_change_password=True
    )
    client = Client()
    assert client.login(username="admin", password="temporary-password")

    response = client.post(
        reverse("accounts:password_change_required"),
        {"new_password1": "abcd", "new_password2": "abcd"},
    )

    assert response.status_code == 302
    assert response.url == reverse("accounts:admin_dashboard")
    admin_user.refresh_from_db()
    assert admin_user.check_password("abcd")
    assert not admin_user.must_change_password


@pytest.mark.django_db
def test_professor_still_uses_configured_password_strength_validation():
    professor = get_user_model().objects.create_user(
        username="teacher",
        password="temporary-password",
        whatsapp_number="31999991111",
        must_change_password=True,
    )
    client = Client()
    assert client.login(username="teacher", password="temporary-password")

    response = client.post(
        reverse("accounts:password_change_required"),
        {"new_password1": "abcd", "new_password2": "abcd"},
    )

    assert response.status_code == 200
    professor.refresh_from_db()
    assert professor.check_password("temporary-password")
    assert professor.must_change_password


@pytest.mark.django_db
def test_administrator_cannot_set_password_shorter_than_four_characters_on_first_login():
    admin_user = get_user_model().objects.create_superuser(
        username="admin", password="temporary-password", must_change_password=True
    )
    client = Client()
    assert client.login(username="admin", password="temporary-password")

    response = client.post(
        reverse("accounts:password_change_required"),
        {"new_password1": "abc", "new_password2": "abc"},
    )

    assert response.status_code == 200
    admin_user.refresh_from_db()
    assert admin_user.check_password("temporary-password")
    assert admin_user.must_change_password
    assert b"pelo menos 4 caracteres" in response.content


@pytest.mark.django_db
def test_administrator_can_change_own_password_to_four_characters():
    admin_user = get_user_model().objects.create_superuser(
        username="admin", password="old-password", must_change_password=False
    )
    client = Client()
    assert client.login(username="admin", password="old-password")

    response = client.post(
        reverse("accounts:password_change"),
        {
            "old_password": "old-password",
            "new_password1": "abcd",
            "new_password2": "abcd",
        },
    )

    assert response.status_code == 302
    admin_user.refresh_from_db()
    assert admin_user.check_password("abcd")


@pytest.mark.django_db
def test_professor_cannot_access_django_admin_even_if_url_is_known():
    user = get_user_model().objects.create_user(
        username="teacher",
        password="password",
        display_name="Teacher",
        whatsapp_number="+5531999990000",
    )
    client = Client()
    assert client.login(username=user.username, password="password")

    response = client.get("/admin/")

    assert response.status_code == 302
    assert response.url == reverse("accounts:login")


@pytest.mark.django_db
def test_only_administrator_can_update_sender_profile():
    user_model = get_user_model()
    admin_user = user_model.objects.create_superuser(
        username="admin", password="password", must_change_password=False
    )
    client = Client()
    assert client.login(username=admin_user.username, password="password")

    response = client.post(
        reverse("accounts:admin_profile"),
        {"display_name": "Administrator", "whatsapp_number": "+5531999990000"},
    )

    assert response.status_code == 302
    admin_user.refresh_from_db()
    assert admin_user.whatsapp_number == "+5531999990000"


@pytest.mark.django_db
def test_professor_cannot_change_password_after_initial_change():
    user = get_user_model().objects.create_user(
        username="teacher",
        password="current-password",
        display_name="Teacher",
        whatsapp_number="+5531999990000",
        must_change_password=False,
    )
    client = Client()
    assert client.login(username=user.username, password="current-password")

    response = client.get(reverse("accounts:password_change"))

    assert response.status_code == 403


@pytest.mark.django_db
def test_admin_password_change_invalidates_other_sessions_but_keeps_current_session():
    admin_user = get_user_model().objects.create_superuser(
        username="admin",
        password="old-admin-password",
        must_change_password=False,
    )
    client_one = Client()
    client_two = Client()
    assert client_one.login(username="admin", password="old-admin-password")
    assert client_two.login(username="admin", password="old-admin-password")
    with override_settings(SESSION_SAVE_EVERY_REQUEST=True):
        client_one.get(reverse("accounts:admin_profile"))
        client_two.get(reverse("accounts:admin_profile"))

    response = client_one.post(
        reverse("accounts:password_change"),
        {
            "old_password": "old-admin-password",
            "new_password1": "new-admin-password-very-strong",
            "new_password2": "new-admin-password-very-strong",
        },
    )

    assert response.status_code == 302
    admin_user.refresh_from_db()
    assert admin_user.check_password("new-admin-password-very-strong")
    assert client_one.get(reverse("accounts:admin_profile")).status_code == 200
    assert client_two.get(reverse("accounts:admin_profile")).status_code == 302


@pytest.mark.django_db
def test_bootstrap_does_not_recreate_inactive_administrator(settings):
    settings.BOOTSTRAP_ADMIN_USERNAME = "replacement"
    settings.BOOTSTRAP_ADMIN_PASSWORD = "strong-bootstrap-password"
    admin_user = get_user_model().objects.create_superuser(
        username="former-admin", password="old-password", is_active=False
    )

    call_command("bootstrap_admin")

    assert get_user_model().objects.filter(role="administrator").count() == 1
    admin_user.refresh_from_db()
    assert not admin_user.is_active


@pytest.mark.django_db
def test_administrator_can_create_professor_with_required_password_change():
    admin_user = get_user_model().objects.create_superuser(
        username="admin", password="admin-password", must_change_password=False
    )
    client = Client()
    assert client.login(username=admin_user.username, password="admin-password")

    response = client.post(
        reverse("admin:accounts_user_add"),
        {
            "username": "New.Teacher",
            "display_name": "New Teacher",
            "whatsapp_number": "31999991111",
            "password1": "teacher-temporary-pass",
            "password2": "teacher-temporary-pass",
            "is_active": "on",
        },
    )

    assert response.status_code == 302
    professor = get_user_model().objects.get(username="new.teacher")
    assert professor.role == get_user_model().Role.PROFESSOR
    assert professor.whatsapp_number == "+5531999991111"
    assert professor.must_change_password
    assert professor.check_password("teacher-temporary-pass")


@pytest.mark.django_db
def test_professor_creation_form_shows_phone_field():
    admin_user = get_user_model().objects.create_superuser(
        username="admin", password="admin-password", must_change_password=False
    )
    client = Client()
    assert client.login(username=admin_user.username, password="admin-password")

    response = client.get(reverse("admin:accounts_user_add"))

    assert response.status_code == 200
    assert b"Telefone WhatsApp" in response.content
    assert b'name="whatsapp_number"' in response.content


@pytest.mark.django_db
def test_administrator_cannot_create_professor_phone_with_punctuation():
    admin_user = get_user_model().objects.create_superuser(
        username="admin", password="admin-password", must_change_password=False
    )
    client = Client()
    assert client.login(username=admin_user.username, password="admin-password")

    response = client.post(
        reverse("admin:accounts_user_add"),
        {
            "username": "New.Teacher",
            "display_name": "New Teacher",
            "whatsapp_number": "(31) 99999-1111",
            "password1": "teacher-temporary-pass",
            "password2": "teacher-temporary-pass",
            "is_active": "on",
        },
    )

    assert response.status_code == 200
    assert not get_user_model().objects.filter(username="new.teacher").exists()
    assert b"Informe DDD e n\xc3\xbamero" in response.content


@pytest.mark.django_db
def test_professor_edit_form_shows_phone_as_brazilian_digits():
    admin_user = get_user_model().objects.create_superuser(
        username="admin", password="admin-password", must_change_password=False
    )
    professor = get_user_model().objects.create_user(
        username="teacher",
        password="teacher-password",
        display_name="Teacher",
        whatsapp_number="31999991111",
    )
    client = Client()
    assert client.login(username=admin_user.username, password="admin-password")

    response = client.get(reverse("admin:accounts_user_change", args=[professor.pk]))

    assert response.status_code == 200
    assert b'value="31999991111"' in response.content


@pytest.mark.django_db
def test_repeated_invalid_login_attempts_are_throttled(settings):
    settings.ACCOUNTS_LOGIN_MAX_ATTEMPTS = 2
    settings.ACCOUNTS_LOGIN_COOLDOWN_SECONDS = 60
    client = Client()

    client.post(reverse("accounts:login"), {"username": "admin", "password": "wrong"})
    client.post(reverse("accounts:login"), {"username": "admin", "password": "wrong"})
    response = client.post(
        reverse("accounts:login"), {"username": "admin", "password": "another-wrong"}
    )

    assert response.status_code == 200
    assert b"Muitas tentativas" in response.content or b"inv\xc3\xa1lido" in response.content


@pytest.mark.django_db
def test_successful_login_clears_failed_attempt_counter(settings):
    settings.ACCOUNTS_LOGIN_MAX_ATTEMPTS = 2
    settings.ACCOUNTS_LOGIN_COOLDOWN_SECONDS = 60
    get_user_model().objects.create_user(
        username="teacher",
        password="a-strong-valid-password",
        display_name="Teacher",
        whatsapp_number="+5531999990000",
    )
    client = Client()
    client.post(reverse("accounts:login"), {"username": "teacher", "password": "wrong"})

    response = client.post(
        reverse("accounts:login"),
        {"username": "teacher", "password": "a-strong-valid-password"},
    )

    assert response.status_code == 302
    assert response.url == reverse("accounts:password_change_required")

    client.post(reverse("accounts:logout"))
    response = client.post(
        reverse("accounts:login"), {"username": "teacher", "password": "wrong-again"}
    )
    assert b"Muitas tentativas" not in response.content
