import pytest
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command


@pytest.mark.django_db
def test_bootstrap_admin_creates_superuser_idempotently(settings):
    settings.DEBUG = True
    settings.BOOTSTRAP_ADMIN_USERNAME = "admin"
    settings.BOOTSTRAP_ADMIN_PASSWORD = "strong-development-password"
    user_model = get_user_model()

    call_command("bootstrap_admin")
    user = user_model.objects.get(username="admin")
    original_password_hash = user.password

    user.set_password("changed-password")
    user.save(update_fields=["password"])
    call_command("bootstrap_admin")

    user.refresh_from_db()
    assert user.is_superuser
    assert user.must_change_password
    assert user.check_password("changed-password")
    assert user.password != original_password_hash


@pytest.mark.django_db
def test_bootstrap_admin_does_not_create_second_administrator(settings):
    settings.DEBUG = True
    settings.BOOTSTRAP_ADMIN_USERNAME = "admin"
    settings.BOOTSTRAP_ADMIN_PASSWORD = "strong-development-password"
    user_model = get_user_model()
    user_model.objects.create_superuser(username="existing-admin", password="existing")

    call_command("bootstrap_admin")

    assert user_model.objects.filter(is_superuser=True).count() == 1
    assert not user_model.objects.filter(username="admin").exists()


@pytest.mark.django_db
def test_bootstrap_admin_reports_username_collision(settings):
    settings.DEBUG = True
    settings.BOOTSTRAP_ADMIN_USERNAME = "admin"
    settings.BOOTSTRAP_ADMIN_PASSWORD = "admin"
    get_user_model().objects.create_user(
        username="admin",
        password="regular",
        display_name="Admin",
        whatsapp_number="+5531999990000",
    )

    with pytest.raises(CommandError, match="non-admin user"):
        call_command("bootstrap_admin")


@pytest.mark.django_db
def test_bootstrap_admin_accepts_four_character_password(settings):
    settings.BOOTSTRAP_ADMIN_USERNAME = "admin"
    settings.BOOTSTRAP_ADMIN_PASSWORD = "abcd"

    call_command("bootstrap_admin")

    assert get_user_model().objects.get(username="admin").check_password("abcd")


@pytest.mark.django_db
def test_bootstrap_admin_rejects_password_shorter_than_four_characters(settings):
    settings.BOOTSTRAP_ADMIN_USERNAME = "admin"
    settings.BOOTSTRAP_ADMIN_PASSWORD = "abc"

    with pytest.raises(CommandError, match="at least 4 characters"):
        call_command("bootstrap_admin")
