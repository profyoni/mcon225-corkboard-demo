import time

from flask import Flask, abort, g, redirect, render_template, request, url_for

app = Flask(__name__)

NOTICES = [
    {"id": 1, "title": "Chess club", "body": "Tuesdays at 5:00 in room 214."},
    {"id": 2, "title": "Bike for sale", "body": "Blue, three speeds, 40 dollars."},
    {"id": 3, "title": "Study group", "body": "Calculus, Sunday at noon."},
]


def find_notice(notice_id):
    for notice in NOTICES:
        if notice["id"] == notice_id:
            return notice
    return None


def next_id():
    if len(NOTICES) == 0:
        return 1
    return NOTICES[-1]["id"] + 1


def is_notice(data):
    return isinstance(data, dict) and "title" in data and "body" in data


def search(q):
    if q is None:
        return NOTICES
    found = []
    for notice in NOTICES:
        if q.lower() in notice["title"].lower():
            found.append(notice)
    return found


def check_notice(title, body):
    errors = {}
    if not isinstance(title, str) or title.strip() == "":
        errors["title"] = "A notice needs a title."
    elif len(title) > 60:
        errors["title"] = "A title can have 60 characters at most."
    if not isinstance(body, str) or body.strip() == "":
        errors["body"] = "A notice needs a body."
    elif len(body) > 280:
        errors["body"] = "A body can have 280 characters at most."
    return errors


def pin(title, body):
    notice = {"id": next_id(), "title": title.strip(), "body": body.strip()}
    NOTICES.append(notice)
    return notice


def not_found(notice_id):
    abort(404, description="There is no notice " + str(notice_id) + ".")


@app.before_request
def start_clock():
    g.start = time.perf_counter()


@app.after_request
def add_timing(response):
    elapsed = (time.perf_counter() - g.start) * 1000
    response.headers["Server-Timing"] = "app;dur=" + str(round(elapsed, 2))
    return response


@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(415)
@app.errorhandler(500)
def show_error(error):
    if request.path.startswith("/api/"):
        return {"error": error.description}, error.code
    return render_template("error.html", error=error), error.code


@app.route("/")
def home():
    q = request.args.get("q", "")
    return render_template("board.html", notices=search(q), q=q, total=len(NOTICES))


@app.route("/about")
def about():
    return render_template("about.html", total=len(NOTICES))


@app.route("/notices/new", methods=["GET", "POST"])
def new_notice():
    if request.method == "GET":
        return render_template("new_notice.html", title="", body="", errors={})
    title = request.form.get("title", "")
    body = request.form.get("body", "")
    errors = check_notice(title, body)
    if errors:
        return render_template("new_notice.html", title=title, body=body, errors=errors), 400
    notice = pin(title, body)
    return redirect(url_for("notice_page", notice_id=notice["id"]))


@app.route("/notices/<int:notice_id>")
def notice_page(notice_id):
    notice = find_notice(notice_id)
    if notice is None:
        not_found(notice_id)
    return render_template("notice.html", notice=notice)


@app.route("/api/notices")
def list_notices():
    return search(request.args.get("q"))


@app.route("/api/notices", methods=["POST"])
def add_notice():
    data = request.get_json()
    if not is_notice(data):
        return {"error": "A notice needs a title and a body."}, 400
    errors = check_notice(data["title"], data["body"])
    if errors:
        return {"error": "The notice was not accepted.", "fields": errors}, 400
    notice = pin(data["title"], data["body"])
    return notice, 201, {"Location": url_for("show_notice", notice_id=notice["id"])}


@app.route("/api/notices/<int:notice_id>")
def show_notice(notice_id):
    notice = find_notice(notice_id)
    if notice is None:
        not_found(notice_id)
    return notice


@app.route("/api/notices/<int:notice_id>", methods=["PUT"])
def replace_notice(notice_id):
    notice = find_notice(notice_id)
    if notice is None:
        not_found(notice_id)
    data = request.get_json()
    if not is_notice(data):
        return {"error": "A notice needs a title and a body."}, 400
    notice["title"] = data["title"]
    notice["body"] = data["body"]
    return notice


@app.route("/api/notices/<int:notice_id>", methods=["DELETE"])
def delete_notice(notice_id):
    notice = find_notice(notice_id)
    if notice is None:
        not_found(notice_id)
    NOTICES.remove(notice)
    return "", 204
