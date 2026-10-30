import pytest
from django.test import Client


@pytest.mark.django_db
def test_health_endpoint_confirms_database_connection():
    response = Client().get("/health/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_root_redirects_to_django_admin():
    response = Client().get("/")

    assert response.status_code == 302
    assert response["Location"] == "/admin/"
