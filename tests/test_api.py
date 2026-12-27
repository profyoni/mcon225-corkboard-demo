import pytest

from app.extensions import db
from app.models import find_user

NEW = {"title": "Lost umbrella", "body": "Black, left in room 310 on Monday."}


@pytest.fixture
def token(app):
    with app.app_context():
        token = find_user("benji").new_token()
        db.session.commit()
    return token


def bearer(token):
    return {"Authorization": "Bearer " + token}


def test_the_list_has_pages(client):
    data = client.get("/api/v1/notices").get_json()
    assert data["total"] == 1
    assert data["items"][0]["title"] == "Chess club"
    assert data["next"] is None


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer made-up"}, {"Authorization": "Basic abc"}])
def test_writing_needs_a_token(client, headers):
    response = client.post("/api/v1/notices", json=NEW, headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.get_json() == {"error": "This request needs a valid token in the header Authorization."}


def test_a_token_pins_in_its_owners_name(client, token):
    response = client.post("/api/v1/notices", json=NEW, headers=bearer(token))
    assert response.status_code == 201
    assert response.get_json() == {"id": 2, "author": "benji", "title": "Lost umbrella",
                                   "body": "Black, left in room 310 on Monday."}


def test_a_token_cannot_delete_another_users_notice(app, client):
    with app.app_context():
        token = find_user("dalia").new_token()
        db.session.commit()
    response = client.delete("/api/v1/notices/1", headers=bearer(token))
    assert response.status_code == 403
    assert client.get("/api/v1/notices/1").status_code == 200


def test_an_error_of_the_api_is_json(client):
    response = client.patch("/api/v1/notices/1")
    assert response.status_code == 405
    assert response.content_type == "application/json"
    assert "error" in response.get_json()


def test_the_owner_replaces_a_notice(client, token):
    changed = {"title": "Chess club", "body": "Now on Wednesdays."}
    response = client.put("/api/v1/notices/1", json=changed, headers=bearer(token))
    assert response.status_code == 200
    assert response.get_json()["body"] == "Now on Wednesdays."


def test_a_put_obeys_the_forms_rules(client, token):
    changed = {"title": "x" * 61, "body": "Too long."}
    response = client.put("/api/v1/notices/1", json=changed, headers=bearer(token))
    assert response.status_code == 400
    assert response.get_json()["fields"] == {"title": ["A title can have 60 characters at most."]}
