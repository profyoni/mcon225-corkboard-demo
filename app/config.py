import os


class Config:
    SECRET_KEY = os.environ["SECRET_KEY"]
    SESSION_COOKIE_SAMESITE = "Lax"
    NOTICES_PER_PAGE = 10
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///corkboard.db")


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


class ProdConfig(Config):
    SESSION_COOKIE_SECURE = True
    PROXY_X_FOR = 3
    PROXY_X_PROTO = 1
