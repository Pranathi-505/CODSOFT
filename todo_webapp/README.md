# Logline — a shared, cloud-synced to-do list

A Flask web app with accounts, shared lists, due dates, and email reminders.

## What's inside
- **Login / Signup** — passwords are hashed, never stored in plain text
- **Profile page** — update your name, email, and password
- **Shared lists** — invite another user by username to collaborate on a list
- **Due date & time** on tasks, with color-coded status (pending / due soon / overdue / done)
- **Email reminders** — a background job checks every 5 minutes for tasks due within the hour and emails everyone on that list
- **Cloud sync** — because everything is stored in one central database instead of a local file, your tasks are the same no matter which device opens the site (once it's deployed somewhere reachable — see below)

## 1. Install and run locally

```bash
# from inside the todo_webapp folder
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000** in your browser. Sign up, create a list, add tasks.

The database (`todo.db`) is created automatically on first run — it's a local SQLite file in the project folder.

## 2. Turn on real email reminders (optional)

By default, the reminder job runs but emails silently fail unless you configure a sender account. Using Gmail as an example:

1. Turn on 2-Step Verification on your Google account.
2. Create an **App Password**: https://myaccount.google.com/apppasswords
3. Set these environment variables before running the app:

```bash
export MAIL_USERNAME="youraddress@gmail.com"
export MAIL_PASSWORD="your-16-character-app-password"
```
(On Windows PowerShell: `$env:MAIL_USERNAME="..."`)

Reminders will then be sent to every collaborator on a list when one of their tasks is due within the hour.

## 3. Make it a real "cloud" app (accessible from anywhere)

Right now the app only runs on your own computer (`127.0.0.1`). To make it truly cloud-synced — usable from your phone, laptop, anywhere — deploy it to a hosting service. Good free/cheap options for a Flask app like this:

- **Render.com** — connect your GitHub repo, it auto-detects Flask, add your `MAIL_USERNAME`/`MAIL_PASSWORD` as environment variables in its dashboard
- **PythonAnywhere** — beginner-friendly, has a free tier
- **Railway.app** — one-click deploy from GitHub

Whichever you choose, you'll want to switch the database from SQLite to a hosted database (like PostgreSQL) for production use, since SQLite files don't survive well on most hosting platforms' ephemeral storage. Render and Railway both offer free PostgreSQL add-ons.

## 4. Push it to GitHub

```bash
git init
git add .
git commit -m "Logline: shared to-do list web app"
git branch -M main
git remote add origin https://github.com/<your-username>/<repo-name>.git
git push -u origin main
```

Add a `.gitignore` with:
```
venv/
__pycache__/
todo.db
*.pyc
```
so your virtual environment and local database don't get committed.

## Project structure
```
todo_webapp/
├── app.py              # routes, auth, reminder scheduler
├── models.py            # User, TaskList, Task database models
├── requirements.txt
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── signup.html
│   ├── dashboard.html
│   ├── list_detail.html
│   └── profile.html
└── static/
    └── style.css
```
