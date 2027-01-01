import os
import re
import secrets
import sqlite3
from datetime import date
from functools import wraps
from pathlib import Path

import click
from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

BASE = Path(__file__).parent
app = Flask(__name__)
app.config.update(
    DATABASE=os.environ.get("DATABASE", str(BASE / "instance" / "agrimesh.db")),
    SESSION_COOKIE_SAMESITE="Lax",
)
Path(app.instance_path).mkdir(exist_ok=True)

key_file = Path(app.instance_path) / "secret_key"
if not key_file.exists():
    key_file.write_text(secrets.token_hex(32))
app.secret_key = os.environ.get("SECRET_KEY") or key_file.read_text()


# ---------- database ----------
def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_error):
    conn = g.pop("db", None)
    if conn:
        conn.close()


def init_db():
    with app.app_context():
        db().executescript((BASE / "schema.sql").read_text())
        # upgrade databases created before the admin panel existed
        if "is_admin" not in [r["name"] for r in db().execute("PRAGMA table_info(farmers)")]:
            db().execute("ALTER TABLE farmers ADD COLUMN is_admin INTEGER NOT NULL DEFAULT 0")


# ---------- security ----------
def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def load_user_and_check_csrf():
    if request.method == "POST":
        sent = request.form.get("csrf", "")
        if not sent or not secrets.compare_digest(sent.encode(), csrf_token().encode()):
            abort(400, "Form expired. Go back, refresh and try again.")
    g.user = None
    if "farmer_id" in session:
        g.user = db().execute("SELECT * FROM farmers WHERE id = ?",
                              (session["farmer_id"],)).fetchone()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


# ---------- public pages and accounts ----------
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name, mobile, village = (request.form.get(k, "").strip()
                                 for k in ("name", "mobile", "village"))
        password = request.form.get("password", "")
        if not (name and village):
            flash("Name and village are required.")
        elif not re.fullmatch(r"[0-9]{10}", mobile):
            flash("Enter a 10-digit mobile number.")
        elif len(password) < 8:
            flash("Password must be at least 8 characters.")
        else:
            try:
                with db() as conn:
                    conn.execute(
                        "INSERT INTO farmers (name, mobile, village, password_hash)"
                        " VALUES (?, ?, ?, ?)",
                        (name, mobile, village, generate_password_hash(password)))
                flash("Registration successful. Please log in.")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("That mobile number is already registered.")
    return render_template("auth.html", mode="register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        user = db().execute("SELECT * FROM farmers WHERE mobile = ?",
                            (request.form.get("mobile", "").strip(),)).fetchone()
        if user and check_password_hash(user["password_hash"],
                                        request.form.get("password", "")):
            session.clear()
            session["farmer_id"] = user["id"]
            return redirect(url_for("dashboard"))
        flash("Wrong mobile number or password.")
    return render_template("auth.html", mode="login")


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# ---------- records: crops, resources, requirements ----------
# field = (column, label, input type, choices)
SECTIONS = {
    "crops": ("My Crops", [
        ("name", "Crop name", "text", None),
        ("area", "Area (acres)", "number", None),
        ("sowing_date", "Sowing date", "date", None),
        ("harvest_date", "Expected harvest", "date", None),
        ("status", "Status", "select", ["Sown", "Growing", "Harvested"])]),
    "resources": ("My Resources", [
        ("name", "Resource name", "text", None),
        ("category", "Category", "select",
         ["Equipment", "Seeds", "Fertilizer", "Water", "Labour", "Other"]),
        ("quantity", "Quantity", "text", None),
        ("status", "Status", "select", ["Available", "In use", "Unavailable"])]),
    "requirements": ("My Requirements", [
        ("name", "What do you need?", "text", None),
        ("quantity", "Quantity", "text", None),
        ("needed_by", "Needed by", "date", None),
        ("status", "Status", "select", ["Open", "Fulfilled"])]),
}


def validate(fields, form):
    values = {}
    for column, label, kind, choices in fields:
        value = form.get(column, "").strip()
        if not value or len(value) > 100:
            return None, f"{label} is required (100 characters at most)."
        try:
            if kind == "number":
                value = float(value)
                if not 0 < value <= 100000:
                    raise ValueError
            elif kind == "date":
                value = date.fromisoformat(value).isoformat()
        except ValueError:
            return None, f"{label} is not valid."
        if choices and value not in choices:
            return None, f"{label} is not valid."
        values[column] = value
    if "harvest_date" in values and values["harvest_date"] < values["sowing_date"]:
        return None, "Harvest date cannot be before sowing date."
    return values, None


def own_record(table, record_id):
    # table is only ever a key of SECTIONS, so it is safe to format into SQL
    row = db().execute(f"SELECT * FROM {table} WHERE id = ? AND farmer_id = ?",
                       (record_id, g.user["id"])).fetchone()
    return row or abort(404)


@app.route("/<any(crops, resources, requirements):table>", methods=["GET", "POST"])
@app.route("/<any(crops, resources, requirements):table>/<int:record_id>",
           methods=["GET", "POST"])
@login_required
def records(table, record_id=None):
    title, fields = SECTIONS[table]
    record = own_record(table, record_id) if record_id else None
    if request.method == "POST":
        values, error = validate(fields, request.form)
        if error:
            flash(error)
            record = request.form
        else:
            columns = list(values)
            with db() as conn:
                if record_id:
                    sets = ", ".join(f"{c} = ?" for c in columns)
                    conn.execute(f"UPDATE {table} SET {sets} WHERE id = ?",
                                 [*values.values(), record_id])
                else:
                    conn.execute(
                        f"INSERT INTO {table} (farmer_id, {', '.join(columns)})"
                        f" VALUES (?{', ?' * len(columns)})",
                        [g.user["id"], *values.values()])
            flash("Saved.")
            return redirect(url_for("records", table=table))
    rows = db().execute(f"SELECT * FROM {table} WHERE farmer_id = ? ORDER BY id DESC",
                        (g.user["id"],)).fetchall()
    return render_template("records.html", title=title, table=table, fields=fields,
                           rows=rows, record=record, record_id=record_id)


@app.post("/<any(crops, resources, requirements):table>/<int:record_id>/delete")
@login_required
def delete(table, record_id):
    own_record(table, record_id)
    with db() as conn:
        conn.execute(f"DELETE FROM {table} WHERE id = ?", (record_id,))
    flash("Deleted.")
    return redirect(url_for("records", table=table))


# ---------- dashboard, community, profile ----------
@app.route("/dashboard")
@login_required
def dashboard():
    counts = {t: db().execute(f"SELECT COUNT(*) FROM {t} WHERE farmer_id = ?",
                              (g.user["id"],)).fetchone()[0] for t in SECTIONS}
    upcoming = db().execute(
        "SELECT * FROM crops WHERE farmer_id = ? AND status != 'Harvested'"
        " ORDER BY harvest_date LIMIT 5", (g.user["id"],)).fetchall()
    return render_template("dashboard.html", counts=counts, upcoming=upcoming)


@app.route("/village")
@login_required
def village():
    def shared(table, status):
        return db().execute(
            f"SELECT t.*, f.name AS farmer, f.village, f.mobile FROM {table} t"
            " JOIN farmers f ON f.id = t.farmer_id"
            " WHERE t.status = ? AND f.id != ? ORDER BY t.id DESC",
            (status, g.user["id"])).fetchall()
    return render_template("village.html",
                           resources=shared("resources", "Available"),
                           requirements=shared("requirements", "Open"))


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        place = request.form.get("village", "").strip()
        if name and place:
            with db() as conn:
                conn.execute("UPDATE farmers SET name = ?, village = ? WHERE id = ?",
                             (name, place, g.user["id"]))
            flash("Profile updated.")
            return redirect(url_for("profile"))
        flash("Name and village are required.")
    return render_template("profile.html")


# ---------- admin ----------
def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not g.user["is_admin"]:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@app.route("/admin")
@admin_required
def admin():
    counts = {t: db().execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("farmers", *SECTIONS)}
    query = request.args.get("q", "").strip()
    like = f"%{query}%"
    farmers = db().execute(
        "SELECT * FROM farmers WHERE name LIKE ? OR village LIKE ? OR mobile LIKE ?"
        " ORDER BY id DESC", (like, like, like)).fetchall()
    return render_template("admin.html", counts=counts, farmers=farmers, query=query)


@app.route("/admin/<any(crops, resources, requirements):table>")
@admin_required
def admin_records(table):
    rows = db().execute(
        f"SELECT t.*, f.name AS farmer, f.village FROM {table} t"
        " JOIN farmers f ON f.id = t.farmer_id ORDER BY t.id DESC").fetchall()
    return render_template("admin_records.html", table=table,
                           fields=SECTIONS[table][1], rows=rows)


@app.post("/admin/farmers/<int:farmer_id>/delete")
@admin_required
def admin_delete_farmer(farmer_id):
    with db() as conn:
        # admins cannot be deleted from the web page
        done = conn.execute("DELETE FROM farmers WHERE id = ? AND is_admin = 0",
                            (farmer_id,)).rowcount
    flash("Farmer deleted." if done else "That account cannot be deleted.")
    return redirect(url_for("admin"))


@app.post("/admin/<any(crops, resources, requirements):table>/<int:record_id>/delete")
@admin_required
def admin_delete_record(table, record_id):
    with db() as conn:
        conn.execute(f"DELETE FROM {table} WHERE id = ?", (record_id,))
    flash("Deleted.")
    return redirect(url_for("admin_records", table=table))


@app.cli.command("make-admin")
@click.argument("mobile")
def make_admin(mobile):
    """Give a registered farmer admin rights."""
    with db() as conn:
        done = conn.execute("UPDATE farmers SET is_admin = 1 WHERE mobile = ?",
                            (mobile,)).rowcount
    click.echo("Admin rights granted." if done else "No account with that mobile number.")


init_db()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
