from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, EqualTo, Length, ValidationError

from .models import find_user


class NoticeForm(FlaskForm):
    title = StringField("Title", validators=[
        DataRequired(message="A notice needs a title."),
        Length(max=60, message="A title can have 60 characters at most."),
    ])
    body = TextAreaField("Body", validators=[
        DataRequired(message="A notice needs a body."),
        Length(max=280, message="A body can have 280 characters at most."),
    ])
    submit = SubmitField("Pin it")


class ReplyForm(FlaskForm):
    body = TextAreaField("Your reply", validators=[
        DataRequired(message="A reply needs some text."),
        Length(max=280, message="A reply can have 280 characters at most."),
    ])
    submit = SubmitField("Reply")


class DeleteForm(FlaskForm):
    submit = SubmitField("Take it down")


class SignUpForm(FlaskForm):
    username = StringField("User name", validators=[
        DataRequired(message="Choose a user name."),
        Length(min=3, max=20, message="A user name has 3 to 20 characters."),
    ])
    password = PasswordField("Password", validators=[
        DataRequired(message="Choose a password."),
        Length(min=15, max=64, message="A password has 15 to 64 characters."),
    ])
    again = PasswordField("The same password again", validators=[
        EqualTo("password", message="The two passwords are not the same."),
    ])
    submit = SubmitField("Sign up")

    def validate_username(self, field):
        if " " in field.data:
            raise ValidationError("A user name cannot have a space in it.")
        if find_user(field.data):
            raise ValidationError("That user name is taken.")


class SignInForm(FlaskForm):
    username = StringField("User name", validators=[DataRequired(message="Type your user name.")])
    password = PasswordField("Password", validators=[DataRequired(message="Type your password.")])
    submit = SubmitField("Sign in")


class SignOutForm(FlaskForm):
    submit = SubmitField("Sign out")
