from functools import wraps

from flask import abort, g, request
from flask_login import current_user
from werkzeug.datastructures import WWWAuthenticate

from .models import user_for_token


def moderator_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user.is_moderator:
            abort(403, description="This page is for moderators.")
        return view(*args, **kwargs)
    return wrapper


def token_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        user = None
        if header.startswith("Bearer "):
            user = user_for_token(header.removeprefix("Bearer "))
        if user is None:
            abort(401, description="This request needs a valid token in the header Authorization.",
                  www_authenticate=WWWAuthenticate("bearer"))
        g.api_user = user
        return view(*args, **kwargs)
    return wrapper
