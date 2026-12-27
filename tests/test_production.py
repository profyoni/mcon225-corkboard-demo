import pytest

from app import create_app
from app.config import ProdConfig
from app.extensions import db


class ProdTestConfig(ProdConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


@pytest.fixture
def prod_client():
    app = create_app(ProdTestConfig)
    with app.app_context():
        db.create_all()
    return app.test_client()


def test_the_cookie_is_for_https_only(prod_client):
    cookie = prod_client.get("/signin").headers["Set-Cookie"]
    assert "; Secure" in cookie
    assert "; HttpOnly" in cookie
    assert "; SameSite=Lax" in cookie


def test_the_proxy_is_believed(prod_client):
    page = prod_client.get("/developers", headers={"X-Forwarded-Proto": "https"}).get_data(as_text=True)
    assert "https://localhost/api/v1/notices" in page


def test_without_a_proxy_nothing_is_believed(client):
    page = client.get("/developers", headers={"X-Forwarded-Proto": "https"}).get_data(as_text=True)
    assert "http://localhost/api/v1/notices" in page
