import hashlib
import secrets

from flask_login import UserMixin
from sqlalchemy import Column, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login

HASH_METHOD = "scrypt:131072:8:1"
ROLES = ["user", "moderator"]


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


class Notice(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(60))
    body: Mapped[str] = mapped_column(String(280))
    author: Mapped[str] = mapped_column(String(40), server_default="stranger")
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", name="fk_notice_user_id"))
    user: Mapped["User | None"] = relationship(back_populates="notices")
    replies: Mapped[list["Reply"]] = relationship(back_populates="notice", cascade="all, delete-orphan")
    tags: Mapped[list["Tag"]] = relationship(secondary="notice_tag", back_populates="notices")

    def to_dict(self):
        return {"id": self.id, "title": self.title, "body": self.body, "author": self.author}


notice_tag = db.Table(
    "notice_tag",
    Column("notice_id", ForeignKey("notice.id"), primary_key=True),
    Column("tag_id", ForeignKey("tag.id"), primary_key=True),
)


class Tag(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(20), unique=True)
    notices: Mapped[list["Notice"]] = relationship(secondary="notice_tag", back_populates="tags")


class Reply(db.Model):
    id: Mapped[int] = mapped_column(primary_key=True)
    body: Mapped[str] = mapped_column(String(280))
    author: Mapped[str] = mapped_column(String(40))
    notice_id: Mapped[int] = mapped_column(ForeignKey("notice.id"))
    notice: Mapped["Notice"] = relationship(back_populates="replies")

    def to_dict(self):
        return {"id": self.id, "author": self.author, "body": self.body}


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(20), unique=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    role: Mapped[str] = mapped_column(String(20), server_default="user")
    token_hash: Mapped[str | None] = mapped_column(String(64), unique=True, index=True)
    notices: Mapped[list["Notice"]] = relationship(back_populates="user", order_by="Notice.id.desc()")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method=HASH_METHOD)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def new_token(self):
        token = secrets.token_urlsafe(32)
        self.token_hash = hash_token(token)
        return token

    @property
    def is_moderator(self):
        return self.role == "moderator"

    def may_edit(self, notice):
        return notice.user_id == self.id

    def may_remove(self, notice):
        return notice.user_id == self.id or self.is_moderator


@login.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def get_notice(notice_id):
    return db.get_or_404(Notice, notice_id, description="There is no notice " + str(notice_id) + ".")


def count_notices():
    return db.session.scalar(db.select(db.func.count(Notice.id)))


def notice_query(q):
    query = db.select(Notice).order_by(Notice.id.desc())
    if q:
        query = query.where(Notice.title.icontains(q))
    return query


def search(q):
    return db.session.scalars(notice_query(q)).all()


def pin(title, body, user=None):
    notice = Notice(title=title.strip(), body=body.strip())
    if user is not None:
        notice.author = user.username
        notice.user_id = user.id
    db.session.add(notice)
    db.session.commit()
    return notice


def ownerless_notices():
    query = db.select(Notice).where(Notice.user_id.is_(None)).order_by(Notice.id.desc())
    return db.session.scalars(query).all()


def find_user(username):
    return db.session.scalar(db.select(User).where(User.username == username))


def user_for_token(token):
    return db.session.scalar(db.select(User).where(User.token_hash == hash_token(token)))


def add_user(username, password):
    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user
