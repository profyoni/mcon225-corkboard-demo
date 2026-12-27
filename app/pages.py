import json
import time

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.orm import selectinload
from werkzeug.exceptions import HTTPException

from .auth import next_page
from .decorators import moderator_required
from .extensions import db
from .forms import DeleteForm, NoticeForm, ReplyForm
from .models import (Notice, Reply, Tag, count_notices, find_user, get_notice, notice_query,
                     ownerless_notices, pin)

bp = Blueprint("pages", __name__, cli_group=None)


@bp.before_app_request
def start_clock():
    g.start = time.perf_counter()


@bp.after_app_request
def add_timing(response):
    if "start" in g:
        elapsed = (time.perf_counter() - g.start) * 1000
        response.headers["Server-Timing"] = "app;dur=" + str(round(elapsed, 2))
    return response


@bp.app_errorhandler(HTTPException)
def show_error(error):
    if request.path.startswith("/api/"):
        response = error.get_response()
        response.data = json.dumps({"error": error.description})
        response.content_type = "application/json"
        return response
    return render_template("error.html", error=error), error.code


@bp.cli.command("seed")
def seed():
    for number in range(1, 38):
        notice = Notice(title="Practice notice " + str(number), body="Made by the seed command.")
        db.session.add(notice)
    db.session.commit()
    print("Added 37 notices.")


@bp.route("/")
def home():
    q = request.args.get("q", "")
    number = request.args.get("page", 1, type=int)
    query = notice_query(q).options(selectinload(Notice.replies), selectinload(Notice.user))
    page = db.paginate(query, page=number, per_page=current_app.config["NOTICES_PER_PAGE"])
    return render_template("board.html", page=page, q=q)


@bp.route("/about")
def about():
    return render_template("about.html", total=count_notices())


@bp.route("/developers")
def developers():
    return render_template("developers.html")


@bp.route("/notices/new", methods=["GET", "POST"])
@login_required
def new_notice():
    form = NoticeForm()
    if form.validate_on_submit():
        notice = pin(form.title.data, form.body.data, current_user)
        flash("Thank you, " + current_user.username + ". Your notice is pinned.")
        return redirect(url_for("pages.notice_page", notice_id=notice.id))
    if request.method == "POST":
        return render_template("notice_form.html", form=form, heading="Pin a notice", button="Pin it"), 400
    return render_template("notice_form.html", form=form, heading="Pin a notice", button="Pin it")


@bp.route("/notices/<int:notice_id>")
def notice_page(notice_id):
    notice = get_notice(notice_id)
    return render_template("notice.html", notice=notice, delete_form=DeleteForm(),
                           reply_form=ReplyForm(prefix="reply"))


def wants_json():
    return request.accept_mimetypes.best == "application/json"


@bp.route("/notices/<int:notice_id>/replies")
def list_replies(notice_id):
    notice = get_notice(notice_id)
    found = []
    for reply in notice.replies:
        found.append(reply.to_dict())
    return found


@bp.route("/notices/<int:notice_id>/replies", methods=["POST"])
@login_required
def add_reply(notice_id):
    notice = get_notice(notice_id)
    form = ReplyForm(prefix="reply")
    if form.validate_on_submit():
        reply = Reply(author=current_user.username, body=form.body.data.strip(), notice=notice)
        db.session.add(reply)
        db.session.commit()
        if wants_json():
            return reply.to_dict(), 201
        flash("Your reply is on the notice.")
        return redirect(url_for("pages.notice_page", notice_id=notice.id))
    if wants_json():
        return {"errors": form.errors}, 400
    return render_template("notice.html", notice=notice, delete_form=DeleteForm(),
                           reply_form=form), 400


@bp.route("/tags/<name>")
def tag_page(name):
    tag = db.first_or_404(db.select(Tag).where(Tag.name == name),
                          description="There is no tag " + name + ".")
    return render_template("tag.html", tag=tag)


@bp.route("/notices/<int:notice_id>/edit", methods=["GET", "POST"])
@login_required
def edit_notice(notice_id):
    notice = get_notice(notice_id)
    if not current_user.may_edit(notice):
        abort(403, description="Only the person who pinned a notice can change it.")
    form = NoticeForm(obj=notice)
    heading = "Edit notice " + str(notice.id)
    if form.validate_on_submit():
        notice.title = form.title.data.strip()
        notice.body = form.body.data.strip()
        db.session.commit()
        flash("Notice " + str(notice.id) + " is changed.")
        return redirect(url_for("pages.notice_page", notice_id=notice.id))
    if request.method == "POST":
        return render_template("notice_form.html", form=form, heading=heading, button="Save"), 400
    return render_template("notice_form.html", form=form, heading=heading, button="Save")


@bp.route("/notices/<int:notice_id>/delete", methods=["POST"])
@login_required
def remove_notice(notice_id):
    notice = get_notice(notice_id)
    if not current_user.may_remove(notice):
        abort(403, description="Only the person who pinned a notice, or a moderator, can take it down.")
    form = DeleteForm()
    if not form.validate_on_submit():
        abort(400, description="This request did not come from Corkboard's own page.")
    db.session.delete(notice)
    db.session.commit()
    flash("Notice " + str(notice_id) + " is taken down.")
    return redirect(next_page())


@bp.route("/users/<username>")
def user_page(username):
    user = find_user(username)
    if user is None:
        abort(404, description="There is no user " + username + ".")
    return render_template("user.html", user=user)


@bp.route("/moderation")
@login_required
@moderator_required
def moderation():
    return render_template("moderation.html", notices=ownerless_notices(), delete_form=DeleteForm())
