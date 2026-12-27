from app.extensions import db
from app.models import Notice, count_notices
from helpers import PASSWORD, form_token, sign_in


def test_the_board_shows_the_notice(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Chess club" in response.get_data(as_text=True)


def test_a_notice_that_does_not_exist(client):
    response = client.get("/notices/999")
    assert response.status_code == 404
    assert "There is no notice 999." in response.get_data(as_text=True)


def test_pinning_needs_a_sign_in(client):
    response = client.get("/notices/new")
    assert response.status_code == 302
    assert response.headers["Location"] == "/signin?next=%2Fnotices%2Fnew"


def test_a_wrong_password(client):
    data = {"csrf_token": form_token(client, "/signin"), "username": "benji", "password": "not-the-password"}
    response = client.post("/signin", data=data)
    assert response.status_code == 400
    assert "Wrong user name or password." in response.get_data(as_text=True)


def test_sign_in_and_pin(app, client):
    assert sign_in(client, "benji").status_code == 302
    data = {"csrf_token": form_token(client, "/notices/new"), "title": "Bike for sale", "body": "Blue, three speeds."}
    response = client.post("/notices/new", data=data)
    assert response.status_code == 302
    assert response.headers["Location"] == "/notices/2"
    with app.app_context():
        notice = db.session.get(Notice, 2)
        assert notice.title == "Bike for sale"
        assert notice.author == "benji"


def test_a_title_that_is_too_long(app, client):
    sign_in(client, "benji")
    data = {"csrf_token": form_token(client, "/notices/new"), "title": "x" * 61, "body": "Too long."}
    response = client.post("/notices/new", data=data)
    assert response.status_code == 400
    assert "A title can have 60 characters at most." in response.get_data(as_text=True)
    with app.app_context():
        assert count_notices() == 1


def test_only_the_owner_takes_a_notice_down(app, client):
    sign_in(client, "dalia")
    data = {"csrf_token": form_token(client, "/notices/1")}
    assert client.post("/notices/1/delete", data=data).status_code == 403
    with app.app_context():
        assert count_notices() == 1


def test_the_owner_takes_a_notice_down(app, client):
    sign_in(client, "benji")
    data = {"csrf_token": form_token(client, "/notices/1")}
    assert client.post("/notices/1/delete", data=data).status_code == 302
    with app.app_context():
        assert count_notices() == 0


def test_a_form_without_its_token_is_refused(client):
    response = client.post("/signin", data={"username": "benji", "password": PASSWORD})
    assert response.status_code == 400
    assert "The CSRF token is missing." in response.get_data(as_text=True)
