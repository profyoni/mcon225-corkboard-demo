from flask import Blueprint, abort, g, request, url_for

from .decorators import token_required
from .extensions import db
from .forms import NoticeForm
from .models import get_notice, notice_query, pin

bp = Blueprint("api", __name__)


def is_notice(data):
    if not isinstance(data, dict):
        return False
    return isinstance(data.get("title"), str) and isinstance(data.get("body"), str)


@bp.route("/notices")
def list_notices():
    q = request.args.get("q", "")
    page = db.paginate(notice_query(q), max_per_page=50)
    items = []
    for notice in page.items:
        items.append(notice.to_dict())
    next_url = None
    if page.has_next:
        next_url = url_for("api.list_notices", q=q or None, page=page.next_num,
                           per_page=page.per_page, _external=True)
    return {"items": items, "page": page.page, "pages": page.pages, "total": page.total,
            "next": next_url}


@bp.route("/notices", methods=["POST"])
@token_required
def add_notice():
    data = request.get_json()
    if not is_notice(data):
        return {"error": "A notice needs a title and a body."}, 400
    form = NoticeForm(meta={"csrf": False})
    if not form.validate():
        return {"error": "The notice was not accepted.", "fields": form.errors}, 400
    notice = pin(form.title.data, form.body.data, g.api_user)
    return notice.to_dict(), 201, {"Location": url_for("api.show_notice", notice_id=notice.id)}


@bp.route("/notices/<int:notice_id>")
def show_notice(notice_id):
    notice = get_notice(notice_id)
    return notice.to_dict()


@bp.route("/notices/<int:notice_id>", methods=["PUT"])
@token_required
def replace_notice(notice_id):
    notice = get_notice(notice_id)
    if not g.api_user.may_edit(notice):
        abort(403, description="Only the person who pinned a notice can change it.")
    data = request.get_json()
    if not is_notice(data):
        return {"error": "A notice needs a title and a body."}, 400
    form = NoticeForm(meta={"csrf": False})
    if not form.validate():
        return {"error": "The notice was not accepted.", "fields": form.errors}, 400
    notice.title = form.title.data.strip()
    notice.body = form.body.data.strip()
    db.session.commit()
    return notice.to_dict()


@bp.route("/notices/<int:notice_id>", methods=["DELETE"])
@token_required
def delete_notice(notice_id):
    notice = get_notice(notice_id)
    if not g.api_user.may_remove(notice):
        abort(403, description="Only the person who pinned a notice, or a moderator, can take it down.")
    db.session.delete(notice)
    db.session.commit()
    return "", 204
