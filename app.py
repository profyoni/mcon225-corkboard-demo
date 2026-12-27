from flask import Flask, request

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


def not_found(notice_id):
    return {"error": "There is no notice " + str(notice_id) + "."}, 404


@app.route("/notices")
def list_notices():
    return NOTICES


@app.route("/notices", methods=["POST"])
def add_notice():
    data = request.get_json()
    if not is_notice(data):
        return {"error": "A notice needs a title and a body."}, 400
    notice = {"id": next_id(), "title": data["title"], "body": data["body"]}
    NOTICES.append(notice)
    return notice, 201


@app.route("/notices/<int:notice_id>")
def show_notice(notice_id):
    notice = find_notice(notice_id)
    if notice is None:
        return not_found(notice_id)
    return notice


@app.route("/notices/<int:notice_id>", methods=["PUT"])
def replace_notice(notice_id):
    notice = find_notice(notice_id)
    if notice is None:
        return not_found(notice_id)
    data = request.get_json()
    if not is_notice(data):
        return {"error": "A notice needs a title and a body."}, 400
    notice["title"] = data["title"]
    notice["body"] = data["body"]
    return notice


@app.route("/notices/<int:notice_id>", methods=["DELETE"])
def delete_notice(notice_id):
    notice = find_notice(notice_id)
    if notice is None:
        return not_found(notice_id)
    NOTICES.remove(notice)
    return "", 204
