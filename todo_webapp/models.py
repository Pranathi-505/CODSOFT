"""
Database models for the To-Do web app.
Uses Flask-SQLAlchemy with SQLite.
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# Association table: which users a list has been shared with
list_shares = db.Table(
    "list_shares",
    db.Column("list_id", db.Integer, db.ForeignKey("task_list.id"), primary_key=True),
    db.Column("user_id", db.Integer, db.ForeignKey("user.id"), primary_key=True),
)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    display_name = db.Column(db.String(80), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    owned_lists = db.relationship("TaskList", backref="owner", lazy=True)

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)


class TaskList(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    tasks = db.relationship(
        "Task", backref="task_list", lazy=True, cascade="all, delete-orphan"
    )
    shared_with = db.relationship(
        "User", secondary=list_shares, backref="shared_lists", lazy=True
    )

    def is_accessible_by(self, user):
        return user.id == self.owner_id or user in self.shared_with

    def collaborators(self):
        """Owner + everyone the list is shared with."""
        return [self.owner] + list(self.shared_with)


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    list_id = db.Column(db.Integer, db.ForeignKey("task_list.id"), nullable=False)
    text = db.Column(db.String(300), nullable=False)
    done = db.Column(db.Boolean, default=False)
    due_at = db.Column(db.DateTime, nullable=True)
    reminder_sent = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def status(self):
        """Used to color-code the task row in the UI."""
        if self.done:
            return "done"
        if self.due_at:
            now = datetime.utcnow()
            if self.due_at < now:
                return "overdue"
            if (self.due_at - now).total_seconds() < 3600 * 12:
                return "due-soon"
        return "pending"
