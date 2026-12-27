from app.api import is_notice
from app.models import hash_token


def test_a_notice_needs_a_title_and_a_body():
    assert is_notice({"title": "Chess club", "body": "Tuesdays."})
    assert not is_notice({"title": "Chess club"})
    assert not is_notice(["Chess club", "Tuesdays."])


def test_a_fingerprint_has_64_characters():
    assert len(hash_token("hello")) == 64
