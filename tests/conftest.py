import os

import pytest

os.environ.setdefault("SECRET_KEY", "a key for the tests only")

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import add_user, pin
from helpers import PASSWORD


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        benji = add_user("benji", PASSWORD)
        add_user("dalia", PASSWORD)
        pin("Chess club", "Tuesdays at 5:00 in room 214.", benji)
    return app


@pytest.fixture
def client(app):
    return app.test_client()
