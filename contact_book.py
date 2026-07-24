"""
Contact Book Application
CODSOFT Task 5

Features:
- Add Contact (name, phone, email, address)
- View Contact List (names + phone numbers)
- Search Contact (by name or phone number)
- Update Contact
- Delete Contact
- Simple, user-friendly Tkinter GUI
- Contacts persisted to contacts.json (in the same folder as this script)
- Password protection (app is locked behind a login/setup screen)
- One-click Call simulation
- Email simulation (compose + simulated send)
"""

import hashlib
import hmac
import json
import os
import secrets
import time
import tkinter as tk
from tkinter import ttk, messagebox

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "contacts.json")
AUTH_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "auth.json")


# ---------------------------------------------------------------------------
# Password helpers (PBKDF2-HMAC-SHA256 with a random salt, no plaintext ever
# stored on disk)
# ---------------------------------------------------------------------------
def _hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 100_000)
    return salt, digest.hex()


def save_password(password):
    salt, digest = _hash_password(password)
    with open(AUTH_FILE, "w", encoding="utf-8") as f:
        json.dump({"salt": salt, "hash": digest}, f)


def has_password():
    return os.path.exists(AUTH_FILE)


def verify_password(password):
    if not has_password():
        return False
    with open(AUTH_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    _, digest = _hash_password(password, data["salt"])
    return hmac.compare_digest(digest, data["hash"])


# ---------------------------------------------------------------------------
# Data layer
# ---------------------------------------------------------------------------
class ContactStore:
    """Handles loading, saving, and CRUD operations for contacts."""

    def __init__(self, filepath=DATA_FILE):
        self.filepath = filepath
        self.contacts = []       # list of dicts: {id, name, phone, email, address}
        self._next_id = 1
        self.load()

    def load(self):
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.contacts = data.get("contacts", [])
                self._next_id = data.get("next_id", 1)
            except (json.JSONDecodeError, OSError):
                self.contacts = []
                self._next_id = 1
        else:
            self.contacts = []
            self._next_id = 1

    def save(self):
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump({"contacts": self.contacts, "next_id": self._next_id}, f, indent=2)

    def add(self, name, phone, email, address):
        contact = {
            "id": self._next_id,
            "name": name.strip(),
            "phone": phone.strip(),
            "email": email.strip(),
            "address": address.strip(),
        }
        self.contacts.append(contact)
        self._next_id += 1
        self.save()
        return contact

    def update(self, contact_id, name, phone, email, address):
        for c in self.contacts:
            if c["id"] == contact_id:
                c["name"] = name.strip()
                c["phone"] = phone.strip()
                c["email"] = email.strip()
                c["address"] = address.strip()
                self.save()
                return c
        return None

    def delete(self, contact_id):
        before = len(self.contacts)
        self.contacts = [c for c in self.contacts if c["id"] != contact_id]
        self.save()
        return len(self.contacts) < before

    def search(self, query):
        q = query.strip().lower()
        if not q:
            return list(self.contacts)
        return [
            c for c in self.contacts
            if q in c["name"].lower() or q in c["phone"].lower()
        ]

    def all_sorted(self):
        return sorted(self.contacts, key=lambda c: c["name"].lower())


# ---------------------------------------------------------------------------
# Login / password-setup screen (gate shown before the contact book opens)
# ---------------------------------------------------------------------------
class LoginWindow(tk.Tk):
    """Shown on startup. Handles first-time password setup and later logins."""

    MAX_ATTEMPTS = 5

    def __init__(self):
        super().__init__()
        self.authenticated = False
        self.attempts_left = self.MAX_ATTEMPTS
        self.first_time = not has_password()

        self.title("Contact Book — Login")
        self.geometry("360x260")
        self.resizable(False, False)
        self.configure(bg="#f4f6f8")

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        wrapper = ttk.Frame(self, padding=20)
        wrapper.pack(fill="both", expand=True)

        icon = "🔒" if not self.first_time else "🔑"
        title_text = "Set a Password" if self.first_time else "Enter Password"
        ttk.Label(wrapper, text=f"{icon}  {title_text}", font=("Segoe UI", 13, "bold")).pack(pady=(0, 4))

        subtitle = (
            "Create a password to protect your contacts."
            if self.first_time
            else "Your contacts are locked. Enter your password to continue."
        )
        ttk.Label(wrapper, text=subtitle, wraplength=300, justify="center").pack(pady=(0, 14))

        self.pw_var = tk.StringVar()
        pw_entry = ttk.Entry(wrapper, textvariable=self.pw_var, show="•", width=28)
        pw_entry.pack(pady=4)
        pw_entry.focus_set()

        self.confirm_var = tk.StringVar()
        if self.first_time:
            confirm_entry = ttk.Entry(wrapper, textvariable=self.confirm_var, show="•", width=28)
            ttk.Label(wrapper, text="Confirm password:").pack(pady=(10, 2))
            confirm_entry.pack(pady=2)

        self.status_var = tk.StringVar(value="")
        ttk.Label(wrapper, textvariable=self.status_var, foreground="#c0392b").pack(pady=(8, 0))

        action_text = "Create & Continue" if self.first_time else "Unlock"
        btn = ttk.Button(wrapper, text=action_text, command=self._submit)
        btn.pack(pady=(14, 0), fill="x")

        self.bind("<Return>", lambda e: self._submit())

    def _submit(self):
        pw = self.pw_var.get()

        if self.first_time:
            confirm = self.confirm_var.get()
            if len(pw) < 4:
                self.status_var.set("Password must be at least 4 characters.")
                return
            if pw != confirm:
                self.status_var.set("Passwords do not match.")
                return
            save_password(pw)
            self.authenticated = True
            self.destroy()
            return

        if verify_password(pw):
            self.authenticated = True
            self.destroy()
        else:
            self.attempts_left -= 1
            if self.attempts_left <= 0:
                messagebox.showerror("Locked Out", "Too many failed attempts. The app will now close.")
                self.authenticated = False
                self.destroy()
            else:
                self.status_var.set(f"Incorrect password. {self.attempts_left} attempt(s) left.")
                self.pw_var.set("")

    def _on_close(self):
        self.authenticated = False
        self.destroy()


# ---------------------------------------------------------------------------
# GUI layer
# ---------------------------------------------------------------------------
class ContactBookApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Contact Book")
        self.geometry("820x480")
        self.minsize(760, 440)
        self.configure(bg="#f4f6f8")

        self.store = ContactStore()
        self.selected_id = None

        self._build_style()
        self._build_layout()
        self._refresh_list()

    # ---------- styling ----------
    def _build_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Treeview", rowheight=26, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        style.configure("TButton", font=("Segoe UI", 10), padding=6)
        style.configure("TLabel", font=("Segoe UI", 10), background="#f4f6f8")
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"), background="#f4f6f8")

    # ---------- layout ----------
    def _build_layout(self):
        header = ttk.Label(self, text="📇  Contact Book", style="Header.TLabel")
        header.pack(anchor="w", padx=16, pady=(14, 6))

        # --- Search bar ---
        search_frame = ttk.Frame(self)
        search_frame.pack(fill="x", padx=16, pady=(0, 8))

        ttk.Label(search_frame, text="Search (name or phone):").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *a: self._on_search())
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side="left", padx=8)
        ttk.Button(search_frame, text="Clear", command=self._clear_search).pack(side="left")

        # --- Main split: list (left) + form (right) ---
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        # Left: contact list
        list_frame = ttk.Frame(body)
        list_frame.pack(side="left", fill="both", expand=True, padx=(0, 12))

        columns = ("name", "phone")
        self.tree = ttk.Treeview(list_frame, columns=columns, show="headings", selectmode="browse")
        self.tree.heading("name", text="Name")
        self.tree.heading("phone", text="Phone Number")
        self.tree.column("name", width=220)
        self.tree.column("phone", width=150)
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="left", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)

        # Right: detail form
        form_frame = ttk.LabelFrame(body, text="Contact Details", padding=14)
        form_frame.pack(side="left", fill="y")

        self.name_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.address_var = tk.StringVar()

        self._form_row(form_frame, "Name*", self.name_var, 0)
        self._form_row(form_frame, "Phone*", self.phone_var, 1)
        self._form_row(form_frame, "Email", self.email_var, 2)
        self._form_row(form_frame, "Address", self.address_var, 3)

        btn_frame = ttk.Frame(form_frame)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=(14, 0), sticky="ew")

        ttk.Button(btn_frame, text="Add", command=self._add_contact).grid(row=0, column=0, padx=4, pady=3, sticky="ew")
        ttk.Button(btn_frame, text="Update", command=self._update_contact).grid(row=0, column=1, padx=4, pady=3, sticky="ew")
        ttk.Button(btn_frame, text="Delete", command=self._delete_contact).grid(row=1, column=0, padx=4, pady=3, sticky="ew")
        ttk.Button(btn_frame, text="Clear Form", command=self._clear_form).grid(row=1, column=1, padx=4, pady=3, sticky="ew")

        btn_frame.columnconfigure(0, weight=1)
        btn_frame.columnconfigure(1, weight=1)

        # Quick actions: one-click call simulation + email simulation
        action_frame = ttk.Frame(form_frame)
        action_frame.grid(row=5, column=0, columnspan=2, pady=(10, 0), sticky="ew")
        ttk.Button(action_frame, text="📞 Call", command=self._simulate_call).grid(row=0, column=0, padx=4, pady=3, sticky="ew")
        ttk.Button(action_frame, text="✉️ Email", command=self._simulate_email).grid(row=0, column=1, padx=4, pady=3, sticky="ew")
        action_frame.columnconfigure(0, weight=1)
        action_frame.columnconfigure(1, weight=1)

        # Status bar
        self.status_var = tk.StringVar(value="Ready.")
        status = ttk.Label(self, textvariable=self.status_var, anchor="w", relief="sunken")
        status.pack(fill="x", side="bottom")

    def _form_row(self, parent, label, var, row):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=5)
        entry = ttk.Entry(parent, textvariable=var, width=28)
        entry.grid(row=row, column=1, pady=5, padx=(8, 0))
        return entry

    # ---------- behavior ----------
    def _refresh_list(self, contacts=None):
        self.tree.delete(*self.tree.get_children())
        data = contacts if contacts is not None else self.store.all_sorted()
        for c in data:
            self.tree.insert("", "end", iid=str(c["id"]), values=(c["name"], c["phone"]))
        self.status_var.set(f"{len(data)} contact(s) shown  |  {len(self.store.contacts)} total")

    def _on_search(self):
        query = self.search_var.get()
        results = self.store.search(query)
        results.sort(key=lambda c: c["name"].lower())
        self._refresh_list(results)

    def _clear_search(self):
        self.search_var.set("")
        self._refresh_list()

    def _on_select(self, event=None):
        selected = self.tree.selection()
        if not selected:
            return
        contact_id = int(selected[0])
        contact = next((c for c in self.store.contacts if c["id"] == contact_id), None)
        if contact:
            self.selected_id = contact["id"]
            self.name_var.set(contact["name"])
            self.phone_var.set(contact["phone"])
            self.email_var.set(contact["email"])
            self.address_var.set(contact["address"])

    def _clear_form(self):
        self.selected_id = None
        self.name_var.set("")
        self.phone_var.set("")
        self.email_var.set("")
        self.address_var.set("")
        self.tree.selection_remove(self.tree.selection())

    def _validate(self):
        if not self.name_var.get().strip():
            messagebox.showwarning("Missing Name", "Please enter a name.")
            return False
        if not self.phone_var.get().strip():
            messagebox.showwarning("Missing Phone", "Please enter a phone number.")
            return False
        return True

    def _add_contact(self):
        if not self._validate():
            return
        self.store.add(
            self.name_var.get(), self.phone_var.get(),
            self.email_var.get(), self.address_var.get()
        )
        self._clear_form()
        self._refresh_list()
        self.status_var.set("Contact added.")

    def _update_contact(self):
        if self.selected_id is None:
            messagebox.showinfo("No Selection", "Select a contact from the list to update.")
            return
        if not self._validate():
            return
        self.store.update(
            self.selected_id, self.name_var.get(), self.phone_var.get(),
            self.email_var.get(), self.address_var.get()
        )
        self._clear_form()
        self._refresh_list()
        self.status_var.set("Contact updated.")

    def _delete_contact(self):
        if self.selected_id is None:
            messagebox.showinfo("No Selection", "Select a contact from the list to delete.")
            return
        confirm = messagebox.askyesno("Confirm Delete", "Delete this contact? This cannot be undone.")
        if confirm:
            self.store.delete(self.selected_id)
            self._clear_form()
            self._refresh_list()
            self.status_var.set("Contact deleted.")

    # ---------- one-click call simulation ----------
    def _simulate_call(self):
        name = self.name_var.get().strip()
        phone = self.phone_var.get().strip()
        if not phone:
            messagebox.showinfo("No Phone Number", "Select or enter a contact with a phone number first.")
            return

        win = tk.Toplevel(self)
        win.title("Calling...")
        win.geometry("300x180")
        win.resizable(False, False)
        win.configure(bg="#1e272e")
        win.grab_set()  # modal-ish

        tk.Label(win, text="📞", font=("Segoe UI", 30), bg="#1e272e", fg="white").pack(pady=(16, 4))
        tk.Label(win, text=name or "Unknown", font=("Segoe UI", 13, "bold"), bg="#1e272e", fg="white").pack()
        tk.Label(win, text=phone, font=("Segoe UI", 11), bg="#1e272e", fg="#dcdde1").pack(pady=(0, 6))

        status_label = tk.Label(win, text="Calling...", font=("Segoe UI", 10), bg="#1e272e", fg="#7bed9f")
        status_label.pack()

        end_btn = ttk.Button(win, text="End Call", command=win.destroy)
        end_btn.pack(pady=14)

        # Simulate ringing -> connected -> auto note in status bar
        def connected():
            if win.winfo_exists():
                status_label.config(text="Connected — 00:01")
                self._tick_call_timer(win, status_label, start=time.time())

        win.after(1500, connected)
        self.status_var.set(f"Simulated call to {name or phone} ({phone}).")

    def _tick_call_timer(self, win, label, start):
        if not win.winfo_exists():
            return
        elapsed = int(time.time() - start)
        mins, secs = divmod(elapsed, 60)
        label.config(text=f"Connected — {mins:02d}:{secs:02d}")
        win.after(1000, lambda: self._tick_call_timer(win, label, start))

    # ---------- email simulation ----------
    def _simulate_email(self):
        name = self.name_var.get().strip()
        email = self.email_var.get().strip()
        if not email:
            messagebox.showinfo("No Email Address", "Select or enter a contact with an email address first.")
            return

        win = tk.Toplevel(self)
        win.title("New Message")
        win.geometry("420x360")
        win.resizable(False, False)
        win.grab_set()

        form = ttk.Frame(win, padding=14)
        form.pack(fill="both", expand=True)

        ttk.Label(form, text="To:").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Label(form, text=email, font=("Segoe UI", 10, "bold")).grid(row=0, column=1, sticky="w", pady=4)

        ttk.Label(form, text="Subject:").grid(row=1, column=0, sticky="w", pady=4)
        subject_var = tk.StringVar()
        ttk.Entry(form, textvariable=subject_var, width=32).grid(row=1, column=1, pady=4, sticky="ew")

        ttk.Label(form, text="Message:").grid(row=2, column=0, sticky="nw", pady=4)
        body_text = tk.Text(form, width=32, height=10, wrap="word", font=("Segoe UI", 10))
        body_text.grid(row=2, column=1, pady=4, sticky="ew")

        send_status = tk.StringVar(value="")
        ttk.Label(form, textvariable=send_status, foreground="#27ae60").grid(row=3, column=0, columnspan=2, pady=(6, 0))

        def send():
            subject = subject_var.get().strip()
            body = body_text.get("1.0", "end").strip()
            if not subject and not body:
                send_status.set("Write a subject or message before sending.")
                return
            send_status.set("Sending...")
            win.after(900, lambda: self._finish_send(win, name, email))

        btn_frame = ttk.Frame(form)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=(12, 0), sticky="ew")
        ttk.Button(btn_frame, text="Send", command=send).pack(side="left", expand=True, fill="x", padx=(0, 4))
        ttk.Button(btn_frame, text="Cancel", command=win.destroy).pack(side="left", expand=True, fill="x", padx=(4, 0))

        form.columnconfigure(1, weight=1)

    def _finish_send(self, win, name, email):
        if win.winfo_exists():
            win.destroy()
        messagebox.showinfo("Email Sent", f"Your simulated email to {name or email} ({email}) was sent.")
        self.status_var.set(f"Simulated email sent to {name or email}.")


if __name__ == "__main__":
    login = LoginWindow()
    login.mainloop()

    if login.authenticated:
        app = ContactBookApp()
        app.mainloop()
