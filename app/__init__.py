import logging

from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from .api import bp as api_bp
from .auth import bp as auth_bp
from .config import Config
from .extensions import db, limiter, login, migrate
from .pages import bp as pages_bp


def create_app(config=Config):
    app = Flask(__name__)
    app.config.from_object(config)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    db.init_app(app)
    migrate.init_app(app, db)
    login.init_app(app)
    limiter.init_app(app)
    if app.config.get("PROXY_X_FOR"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=app.config["PROXY_X_FOR"], x_proto=app.config["PROXY_X_PROTO"])
    app.register_blueprint(pages_bp)
    limiter.limit("60 per minute", error_message="Too many requests. This API answers 60 a minute for each address.")(api_bp)
    app.register_blueprint(api_bp, url_prefix="/api/v1")
    app.register_blueprint(auth_bp)
    return app
