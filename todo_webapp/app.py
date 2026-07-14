"""
To-Do List Web App
------------------
Flask application with:
    - Login / signup (secure password hashing)
    - User profiles
    - Shared task lists (collaborate with other users)
    - Due dates/times on tasks
    - Background job that emails reminders for tasks coming due
    - Central database = your tasks sync across any device that opens the site

Run locally with:
    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
"""

import os
from datetime import datetime, timedelta

from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user,
)
from flask_mail import Mail, Message
from apscheduler.schedulers.background import BackgroundScheduler

from models import db, User, TaskList, Task

# ---------------------------------------------------------------------------
# App & config
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///todo.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# --- Email settings (reminders) ---
# Fill these in as environment variables before running for real reminders.
# Example for Gmail: create an "App Password" at https://myaccount.google.com/apppasswords
app.config["MAIL_SERVER"] = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
app.config["MAIL_PORT"] = int(os.environ.get("MAIL_PORT", 587))
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USERNAME"] = os.environ.get("MAIL_USERNAME", "")
app.config["MAIL_PASSWORD"] = os.environ.get("MAIL_PASSWORD", "")
app.config["MAIL_DEFAULT_SENDER"] = os.environ.get("MAIL_USERNAME", "")

db.init_app(app)
mail = Mail(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip().lower()
        display_name = request.form["display_name"].strip() or username
        password = request.form["password"]

        if User.query.filter_by(username=username).first():
            flash("That username is already taken.", "error")
            return redirect(url_for("signup"))
        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "error")
            return redirect(url_for("signup"))

        user = User(username=username, email=email, display_name=display_name)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        login_user(user)
        flash("Welcome! Your account has been created.", "success")
        return redirect(url_for("dashboard"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("dashboard"))

        flash("Incorrect username or password.", "error")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Dashboard & lists
# ---------------------------------------------------------------------------
@app.route("/")
@login_required
def dashboard():
    owned = TaskList.query.filter_by(owner_id=current_user.id).all()
    shared = current_user.shared_lists
    return render_template("dashboard.html", owned=owned, shared=shared)


@app.route("/list/new", methods=["POST"])
@login_required
def new_list():
    name = request.form["name"].strip()
    if name:
        task_list = TaskList(name=name, owner_id=current_user.id)
        db.session.add(task_list)
        db.session.commit()
        flash(f'List "{name}" created.', "success")
    return redirect(url_for("dashboard"))


@app.route("/list/<int:list_id>")
@login_required
def list_detail(list_id):
    task_list = db.get_or_404(TaskList, list_id)
    if not task_list.is_accessible_by(current_user):
        flash("You don't have access to that list.", "error")
        return redirect(url_for("dashboard"))

    tasks = (
        Task.query.filter_by(list_id=list_id)
        .order_by(Task.done.asc(), Task.due_at.asc().nulls_last())
        .all()
    )
    return render_template("list_detail.html", task_list=task_list, tasks=tasks)


@app.route("/list/<int:list_id>/share", methods=["POST"])
@login_required
def share_list(list_id):
    task_list = db.get_or_404(TaskList, list_id)
    if task_list.owner_id != current_user.id:
        flash("Only the list owner can share it.", "error")
        return redirect(url_for("list_detail", list_id=list_id))

    username = request.form["username"].strip()
    target = User.query.filter_by(username=username).first()

    if not target:
        flash(f'No user found with username "{username}".', "error")
    elif target.id == current_user.id:
        flash("You already own this list.", "error")
    elif target in task_list.shared_with:
        flash(f"{username} already has access.", "error")
    else:
        task_list.shared_with.append(target)
        db.session.commit()
        flash(f"List shared with {username}.", "success")

    return redirect(url_for("list_detail", list_id=list_id))


@app.route("/list/<int:list_id>/delete", methods=["POST"])
@login_required
def delete_list(list_id):
    task_list = db.get_or_404(TaskList, list_id)
    if task_list.owner_id != current_user.id:
        flash("Only the list owner can delete it.", "error")
        return redirect(url_for("dashboard"))
    db.session.delete(task_list)
    db.session.commit()
    flash("List deleted.", "success")
    return redirect(url_for("dashboard"))


# ---------------------------------------------------------------------------
# Task routes
# ---------------------------------------------------------------------------
@app.route("/list/<int:list_id>/task/new", methods=["POST"])
@login_required
def new_task(list_id):
    task_list = db.get_or_404(TaskList, list_id)
    if not task_list.is_accessible_by(current_user):
        flash("You don't have access to that list.", "error")
        return redirect(url_for("dashboard"))

    text = request.form["text"].strip()
    due_date = request.form.get("due_date")
    due_time = request.form.get("due_time")

    due_at = None
    if due_date:
        time_part = due_time if due_time else "23:59"
        due_at = datetime.strptime(f"{due_date} {time_part}", "%Y-%m-%d %H:%M")

    if text:
        task = Task(list_id=list_id, text=text, due_at=due_at)
        db.session.add(task)
        db.session.commit()

    return redirect(url_for("list_detail", list_id=list_id))


@app.route("/task/<int:task_id>/toggle", methods=["POST"])
@login_required
def toggle_task(task_id):
    task = db.get_or_404(Task, task_id)
    if not task.task_list.is_accessible_by(current_user):
        flash("You don't have access to that task.", "error")
        return redirect(url_for("dashboard"))
    task.done = not task.done
    db.session.commit()
    return redirect(url_for("list_detail", list_id=task.list_id))


@app.route("/task/<int:task_id>/edit", methods=["POST"])
@login_required
def edit_task(task_id):
    task = db.get_or_404(Task, task_id)
    if not task.task_list.is_accessible_by(current_user):
        flash("You don't have access to that task.", "error")
        return redirect(url_for("dashboard"))

    task.text = request.form["text"].strip() or task.text
    due_date = request.form.get("due_date")
    due_time = request.form.get("due_time")
    if due_date:
        time_part = due_time if due_time else "23:59"
        task.due_at = datetime.strptime(f"{due_date} {time_part}", "%Y-%m-%d %H:%M")
        task.reminder_sent = False
    else:
        task.due_at = None

    db.session.commit()
    return redirect(url_for("list_detail", list_id=task.list_id))


@app.route("/task/<int:task_id>/delete", methods=["POST"])
@login_required
def delete_task(task_id):
    task = db.get_or_404(Task, task_id)
    if not task.task_list.is_accessible_by(current_user):
        flash("You don't have access to that task.", "error")
        return redirect(url_for("dashboard"))
    list_id = task.list_id
    db.session.delete(task)
    db.session.commit()
    return redirect(url_for("list_detail", list_id=list_id))


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        current_user.display_name = request.form["display_name"].strip()
        current_user.email = request.form["email"].strip().lower()

        new_password = request.form.get("new_password")
        if new_password:
            current_user.set_password(new_password)

        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("profile"))

    return render_template("profile.html")


# ---------------------------------------------------------------------------
# Email reminder background job
# ---------------------------------------------------------------------------
def send_due_reminders():
    """Checks for tasks due within the next hour (or overdue) and emails collaborators."""
    with app.app_context():
        soon = datetime.utcnow() + timedelta(hours=1)
        due_tasks = Task.query.filter(
            Task.done.is_(False),
            Task.reminder_sent.is_(False),
            Task.due_at.isnot(None),
            Task.due_at <= soon,
        ).all()

        for task in due_tasks:
            recipients = [u.email for u in task.task_list.collaborators()]
            if recipients and app.config["MAIL_USERNAME"]:
                try:
                    msg = Message(
                        subject=f'Reminder: "{task.text}" is due soon',
                        recipients=recipients,
                        body=(
                            f'Task "{task.text}" in list "{task.task_list.name}" '
                            f'is due at {task.due_at.strftime("%Y-%m-%d %H:%M")}.'
                        ),
                    )
                    mail.send(msg)
                except Exception as exc:  # noqa: BLE001
                    print(f"Reminder email failed for task {task.id}: {exc}")
            task.reminder_sent = True

        if due_tasks:
            db.session.commit()


scheduler = BackgroundScheduler()
scheduler.add_job(func=send_due_reminders, trigger="interval", minutes=5)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    scheduler.start()
    app.run(debug=True)
