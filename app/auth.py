import click
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import login_user, logout_user

from .extensions import db, limiter
from .forms import SignInForm, SignOutForm, SignUpForm
from .models import ROLES, add_user, find_user

bp = Blueprint("auth", __name__, cli_group=None)


@bp.app_context_processor
def add_signout_form():
    return {"signout_form": SignOutForm()}


@bp.cli.command("role")
@click.argument("username")
@click.argument("role")
def set_role(username, role):
    user = find_user(username)
    if user is None:
        raise click.ClickException("There is no user " + username + ".")
    if role not in ROLES:
        raise click.ClickException("A role is one of: " + ", ".join(ROLES) + ".")
    user.role = role
    db.session.commit()
    print(username + " now has the role " + role + ".")


@bp.cli.command("token")
@click.argument("username")
def make_token(username):
    user = find_user(username)
    if user is None:
        raise click.ClickException("There is no user " + username + ".")
    token = user.new_token()
    db.session.commit()
    print("A new token for " + username + ". Copy it now: it is not shown again.")
    print(token)


def next_page():
    target = request.args.get("next", "")
    if target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return url_for("pages.home")


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    form = SignUpForm()
    if form.validate_on_submit():
        user = add_user(form.username.data, form.password.data)
        flash("Welcome, " + user.username + ". Your account is ready.")
        return redirect(url_for("pages.home"))
    if request.method == "POST":
        return render_template("signup.html", form=form), 400
    return render_template("signup.html", form=form)


@bp.route("/signin", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"], error_message="Too many attempts to sign in. Wait a minute, and try again.")
def signin():
    form = SignInForm()
    if form.validate_on_submit():
        user = find_user(form.username.data)
        if user is not None and user.check_password(form.password.data):
            login_user(user)
            flash("Signed in as " + user.username + ".")
            return redirect(next_page())
        current_app.logger.warning("Failed sign-in for %r from %s", form.username.data, request.remote_addr)
        form.password.errors.append("Wrong user name or password.")
    if request.method == "POST":
        return render_template("signin.html", form=form), 400
    return render_template("signin.html", form=form)


@bp.route("/signout", methods=["POST"])
def signout():
    form = SignOutForm()
    if not form.validate_on_submit():
        abort(400, description="This request did not come from Corkboard's own page.")
    logout_user()
    flash("Signed out.")
    return redirect(url_for("pages.home"))
