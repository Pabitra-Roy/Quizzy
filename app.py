"""Computational Science Quiz Game - Flask application."""
import random
import re
import secrets
import sqlite3
import time
from datetime import datetime, timezone
from functools import wraps

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from database.db import get_db, init_app as init_db_teardown, transaction
from database.init_db import init_db

LEVELS = ("easy", "medium", "hard")
LEVEL_META = {
    "easy": {"title": "Easy", "tagline": "Fundamental concepts"},
    "medium": {"title": "Medium", "tagline": "Application, code tracing and calculations"},
    "hard": {"title": "Hard", "tagline": "Multistep reasoning and advanced fundamentals"},
}
QUESTIONS_PER_LEVEL = 20
SECONDS_PER_QUESTION = 20
GRACE_SECONDS = 2  # network-latency allowance for an answer sent right at the deadline
PASS_PERCENT = 80
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DUMMY_HASH = generate_password_hash("dummy-password-for-timing")


# --------------------------------------------------------------------------
# Pure helpers
# --------------------------------------------------------------------------
def now():
    return time.time()


def utc_stamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def calculate_percentage(correct, total):
    return round(correct * 100 / total, 1)


def is_passing(correct, total):
    """True when correct/total >= 80%, using exact integer arithmetic."""
    return correct * 100 >= PASS_PERCENT * total


def motivational_message(percentage, passed):
    if percentage == 100:
        return "Flawless victory!", "A perfect score. Your fundamentals are rock solid."
    if percentage >= 90:
        return "Outstanding!", "Almost perfect. You clearly know your computer science."
    if passed:
        return "Well done!", "You cleared the 80% bar. Keep that momentum going."
    if percentage >= 60:
        return "So close!", "You are only a few answers away from passing. Review the explanations and try again."
    if percentage >= 40:
        return "Good effort!", "You have a base to build on. Study the explanations below and give it another shot."
    return "Keep going!", "Every expert started here. Read the explanations, then retry. You will improve quickly."


def split_blocks(text):
    """Split question text into prose and ```code``` blocks for rendering."""
    out = []
    for i, part in enumerate(text.split("```")):
        if i % 2 == 1:
            out.append({"code": True, "text": part.strip("\n")})
        elif part.strip():
            out.append({"code": False, "text": part.strip()})
    return out


# --------------------------------------------------------------------------
# Progress helpers
# --------------------------------------------------------------------------
def get_progress(db, user_id):
    db.executemany("INSERT OR IGNORE INTO user_progress (user_id, level) VALUES (?, ?)",
                   [(user_id, lvl) for lvl in LEVELS])
    rows = db.execute("SELECT * FROM user_progress WHERE user_id = ?", (user_id,)).fetchall()
    return {r["level"]: dict(r) for r in rows}


def is_unlocked(progress, level):
    idx = LEVELS.index(level)
    return idx == 0 or progress[LEVELS[idx - 1]]["passed"] == 1


def all_passed(progress):
    return all(progress[lvl]["passed"] == 1 for lvl in LEVELS)


def build_level_cards(db, user_id):
    progress = get_progress(db, user_id)
    active = {r["level"]: r["id"] for r in db.execute(
        "SELECT id, level FROM quiz_results WHERE user_id = ? AND status = 'in_progress'", (user_id,))}
    cards = []
    for lvl in LEVELS:
        p = progress[lvl]
        unlocked = is_unlocked(progress, lvl)
        if p["passed"]:
            status = "passed"
        elif unlocked:
            status = "available"
        else:
            status = "locked"
        cards.append({
            "key": lvl, "title": LEVEL_META[lvl]["title"], "tagline": LEVEL_META[lvl]["tagline"],
            "status": status, "unlocked": unlocked, "attempts": p["attempts"],
            "best_percentage": p["best_percentage"], "active_attempt_id": active.get(lvl),
        })
    return cards, all_passed(progress)


# --------------------------------------------------------------------------
# Quiz engine helpers (call inside a transaction)
# --------------------------------------------------------------------------
def fetch_attempt(db, attempt_id, user_id):
    row = db.execute("SELECT * FROM quiz_results WHERE id = ? AND user_id = ?",
                     (attempt_id, user_id)).fetchone()
    return dict(row) if row else None


def finalize_attempt(db, attempt_id):
    """Score an attempt on the backend and update progress. Idempotent."""
    attempt = db.execute("SELECT * FROM quiz_results WHERE id = ?", (attempt_id,)).fetchone()
    if attempt is None or attempt["status"] != "in_progress":
        return False
    row = db.execute(
        """SELECT COALESCE(SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END), 0) AS correct,
                  COALESCE(SUM(CASE WHEN selected_option IS NOT NULL AND is_correct = 0 THEN 1 ELSE 0 END), 0) AS incorrect,
                  COALESCE(SUM(CASE WHEN selected_option IS NULL THEN 1 ELSE 0 END), 0) AS unanswered
           FROM quiz_answers WHERE attempt_id = ? AND answered_at IS NOT NULL""",
        (attempt_id,)).fetchone()
    total = attempt["total_questions"]
    correct, incorrect, unanswered = row["correct"], row["incorrect"], row["unanswered"]
    percentage = calculate_percentage(correct, total)
    passed = 1 if is_passing(correct, total) else 0
    stamp = utc_stamp()
    cur = db.execute(
        """UPDATE quiz_results
              SET status = 'completed', correct_count = ?, incorrect_count = ?, unanswered_count = ?,
                  percentage = ?, passed = ?, completed_at = ?
            WHERE id = ? AND status = 'in_progress'""",
        (correct, incorrect, unanswered, percentage, passed, stamp, attempt_id))
    if cur.rowcount != 1:
        return False
    db.execute("INSERT OR IGNORE INTO user_progress (user_id, level) VALUES (?, ?)",
               (attempt["user_id"], attempt["level"]))
    # Progress only ever improves: 'passed' is never reset by a later failed retry.
    db.execute(
        """UPDATE user_progress
              SET attempts = attempts + 1,
                  best_percentage = MAX(best_percentage, ?),
                  best_correct = MAX(best_correct, ?),
                  passed_at = CASE WHEN passed = 0 AND ? = 1 THEN ? ELSE passed_at END,
                  passed = CASE WHEN passed = 1 OR ? = 1 THEN 1 ELSE 0 END
            WHERE user_id = ? AND level = ?""",
        (percentage, correct, passed, stamp, passed, attempt["user_id"], attempt["level"]))
    return True


def settle_current(db, attempt_id, t):
    """Lock overdue questions and return (current_row, just_served).

    Returns (None, False) once every question is closed (the attempt is then
    finalised). A question's 20 s countdown starts the first time it is served
    and is stored server-side, so refreshing the page cannot reset it.
    """
    while True:
        cur = db.execute(
            "SELECT * FROM quiz_answers WHERE attempt_id = ? AND answered_at IS NULL "
            "ORDER BY position LIMIT 1", (attempt_id,)).fetchone()
        if cur is None:
            finalize_attempt(db, attempt_id)
            return None, False
        if cur["served_at"] is None:
            db.execute("UPDATE quiz_answers SET served_at = ? WHERE id = ?", (t, cur["id"]))
            return db.execute("SELECT * FROM quiz_answers WHERE id = ?", (cur["id"],)).fetchone(), True
        if t - cur["served_at"] >= SECONDS_PER_QUESTION + GRACE_SECONDS:
            db.execute(
                "UPDATE quiz_answers SET selected_option = NULL, is_correct = 0, answered_at = ? "
                "WHERE id = ? AND answered_at IS NULL",
                (cur["served_at"] + SECONDS_PER_QUESTION, cur["id"]))
            continue
        return cur, False


# --------------------------------------------------------------------------
# Application factory
# --------------------------------------------------------------------------
def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    init_db(app.config["DATABASE"])
    init_db_teardown(app)
    app.add_template_filter(split_blocks, "blocks")

    # ---- request hooks -------------------------------------------------
    @app.before_request
    def load_user_and_check_csrf():
        if request.endpoint == "static":
            return None
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(16)
        g.user = None
        uid = session.get("user_id")
        if uid is not None:
            row = get_db().execute("SELECT id, name, email FROM users WHERE id = ?", (uid,)).fetchone()
            if row is None:
                session.pop("user_id", None)
            else:
                g.user = dict(row)
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
            if not secrets.compare_digest(sent.encode(), session["csrf_token"].encode()):
                if request.path.startswith("/api/"):
                    return jsonify(error="Invalid CSRF token."), 400
                abort(400, description="Your session expired or the form was invalid. Please go back and try again.")
        return None

    @app.after_request
    def add_headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "same-origin"
        if request.endpoint != "static":
            resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.context_processor
    def inject_globals():
        return {"csrf_token": lambda: session.get("csrf_token", ""), "pass_percent": PASS_PERCENT,
                "seconds_per_question": SECONDS_PER_QUESTION}

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        if request.path.startswith("/api/"):
            return jsonify(error=err.description), err.code
        return render_template("error.html", code=err.code, name=err.name,
                               description=err.description), err.code

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                if request.path.startswith("/api/"):
                    return jsonify(error="Authentication required."), 401
                return redirect(url_for("login"))
            return view(*args, **kwargs)
        return wrapped

    # ---- authentication ------------------------------------------------
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user:
            return redirect(url_for("index"))
        errors, form = [], {}
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm = request.form.get("confirm_password", "")
            form = {"name": name, "email": email}
            if not 2 <= len(name) <= 80:
                errors.append("Name must be between 2 and 80 characters.")
            if len(email) > 120 or not EMAIL_RE.match(email):
                errors.append("Please enter a valid email address.")
            if len(password) < 8:
                errors.append("Password must be at least 8 characters long.")
            elif not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
                errors.append("Password must contain at least one letter and one number.")
            if password != confirm:
                errors.append("Password and confirmation do not match.")
            if not errors:
                db = get_db()
                try:
                    with transaction(db):
                        cur = db.execute(
                            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                            (name, email, generate_password_hash(password)))
                        db.executemany("INSERT INTO user_progress (user_id, level) VALUES (?, ?)",
                                       [(cur.lastrowid, lvl) for lvl in LEVELS])
                except sqlite3.IntegrityError:
                    errors.append("An account with that email already exists.")
                else:
                    flash("Account created. Please log in.", "success")
                    return redirect(url_for("login"))
            return render_template("register.html", errors=errors, form=form), 400
        return render_template("register.html", errors=errors, form=form)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user:
            return redirect(url_for("index"))
        error, email = None, ""
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            # Always run a hash check so response time does not reveal whether the email exists.
            ok = check_password_hash(user["password_hash"] if user else DUMMY_HASH, password)
            if user and ok:
                session.clear()
                session["user_id"] = user["id"]
                session["csrf_token"] = secrets.token_hex(16)
                session.permanent = True
                return redirect(url_for("index"))
            error = "Invalid email or password."
            return render_template("login.html", error=error, email=email), 401
        return render_template("login.html", error=error, email=email)

    @app.post("/logout")
    def logout():
        session.clear()
        flash("You have been logged out.", "success")
        return redirect(url_for("login"))

    # ---- pages ---------------------------------------------------------
    @app.route("/")
    @login_required
    def index():
        cards, completed = build_level_cards(get_db(), g.user["id"])
        return render_template("index.html", levels=cards, completed=completed)

    @app.route("/levels")
    @login_required
    def levels():
        db = get_db()
        cards, completed = build_level_cards(db, g.user["id"])
        history = [dict(r) for r in db.execute(
            """SELECT id, level, correct_count, incorrect_count, unanswered_count, total_questions,
                      percentage, passed, completed_at
                 FROM quiz_results WHERE user_id = ? AND status = 'completed'
             ORDER BY id DESC LIMIT 50""", (g.user["id"],))]
        return render_template("level.html", levels=cards, completed=completed, history=history,
                               level_meta=LEVEL_META)

    @app.post("/quiz/start/<level>")
    @login_required
    def start_quiz(level):
        if level not in LEVELS:
            abort(404)
        db, uid = get_db(), g.user["id"]
        blocked, attempt_id = False, None
        with transaction(db):
            progress = get_progress(db, uid)
            if not is_unlocked(progress, level):
                blocked = True
            else:
                active = db.execute(
                    "SELECT id FROM quiz_results WHERE user_id = ? AND level = ? AND status = 'in_progress'",
                    (uid, level)).fetchone()
                if active:
                    attempt_id = active["id"]
                else:
                    ids = [r["id"] for r in db.execute("SELECT id FROM questions WHERE level = ?", (level,))]
                    if len(ids) != QUESTIONS_PER_LEVEL:
                        abort(500, description="The question bank is incomplete. Run the database initialiser.")
                    random.shuffle(ids)
                    cur = db.execute(
                        "INSERT INTO quiz_results (user_id, level, total_questions, started_at) VALUES (?, ?, ?, ?)",
                        (uid, level, QUESTIONS_PER_LEVEL, utc_stamp()))
                    attempt_id = cur.lastrowid
                    db.executemany(
                        "INSERT INTO quiz_answers (attempt_id, question_id, position) VALUES (?, ?, ?)",
                        [(attempt_id, qid, pos) for pos, qid in enumerate(ids, start=1)])
        if blocked:
            flash(f"The {LEVEL_META[level]['title']} level is locked. Pass the previous level with at least "
                  f"{PASS_PERCENT}% first.", "error")
            return redirect(url_for("levels"))
        return redirect(url_for("quiz", attempt_id=attempt_id))

    @app.route("/quiz/<int:attempt_id>")
    @login_required
    def quiz(attempt_id):
        attempt = fetch_attempt(get_db(), attempt_id, g.user["id"])
        if attempt is None:
            abort(404)
        if attempt["status"] == "completed":
            return redirect(url_for("result", attempt_id=attempt_id))
        return render_template("quiz.html", attempt=attempt, level_title=LEVEL_META[attempt["level"]]["title"])

    # ---- quiz API ------------------------------------------------------
    def finished_payload(attempt_id):
        return {"finished": True, "redirect": url_for("result", attempt_id=attempt_id)}

    @app.get("/api/attempts/<int:attempt_id>/question")
    @login_required
    def api_question(attempt_id):
        db = get_db()
        attempt = fetch_attempt(db, attempt_id, g.user["id"])
        if attempt is None:
            return jsonify(error="Attempt not found."), 404
        if attempt["status"] == "completed":
            return jsonify(finished_payload(attempt_id))
        t = now()
        with transaction(db):
            cur, _ = settle_current(db, attempt_id, t)
            if cur is None:
                return jsonify(finished_payload(attempt_id))
            q = db.execute(
                "SELECT subject, question_text, option_a, option_b, option_c, option_d "
                "FROM questions WHERE id = ?", (cur["question_id"],)).fetchone()
        remaining = max(0.0, SECONDS_PER_QUESTION - (t - cur["served_at"]))
        return jsonify({
            "finished": False,
            "position": cur["position"],
            "total": attempt["total_questions"],
            "subject": q["subject"],
            "question": q["question_text"],
            "options": {"A": q["option_a"], "B": q["option_b"], "C": q["option_c"], "D": q["option_d"]},
            "seconds_total": SECONDS_PER_QUESTION,
            "seconds_remaining": round(remaining, 2),
        })

    @app.post("/api/attempts/<int:attempt_id>/answer")
    @login_required
    def api_answer(attempt_id):
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Invalid request body."), 400
        position, selected = data.get("position"), data.get("selected")
        if not isinstance(position, int) or isinstance(position, bool):
            return jsonify(error="Invalid question position."), 400
        if selected is not None and selected not in ("A", "B", "C", "D"):
            return jsonify(error="Invalid option."), 400

        db = get_db()
        attempt = fetch_attempt(db, attempt_id, g.user["id"])
        if attempt is None:
            return jsonify(error="Attempt not found."), 404
        if attempt["status"] == "completed":
            return jsonify({**finished_payload(attempt_id), "recorded": False}), 409

        t = now()
        status, body = 200, None
        with transaction(db):
            cur, just_served = settle_current(db, attempt_id, t)
            if cur is None:
                status, body = 409, {**finished_payload(attempt_id), "recorded": False}
            elif just_served or cur["position"] != position:
                # Stale/duplicate submission, or the question was already closed by the timer.
                status, body = 409, {"recorded": False, "finished": False,
                                     "error": "That question is no longer open."}
            else:
                correct = db.execute("SELECT correct_option FROM questions WHERE id = ?",
                                     (cur["question_id"],)).fetchone()["correct_option"]
                is_correct = 1 if selected is not None and selected == correct else 0
                upd = db.execute(
                    "UPDATE quiz_answers SET selected_option = ?, is_correct = ?, answered_at = ? "
                    "WHERE id = ? AND answered_at IS NULL", (selected, is_correct, t, cur["id"]))
                if upd.rowcount != 1:
                    status, body = 409, {"recorded": False, "finished": False,
                                         "error": "That question is no longer open."}
                else:
                    left = db.execute(
                        "SELECT COUNT(*) AS n FROM quiz_answers WHERE attempt_id = ? AND answered_at IS NULL",
                        (attempt_id,)).fetchone()["n"]
                    if left == 0:
                        finalize_attempt(db, attempt_id)
                        body = {"recorded": True, **finished_payload(attempt_id)}
                    else:
                        body = {"recorded": True, "finished": False}
        return jsonify(body), status

    # ---- results -------------------------------------------------------
    @app.route("/result/<int:attempt_id>")
    @login_required
    def result(attempt_id):
        db = get_db()
        attempt = fetch_attempt(db, attempt_id, g.user["id"])
        if attempt is None:
            abort(404)
        if attempt["status"] != "completed":
            return redirect(url_for("quiz", attempt_id=attempt_id))
        review = []
        for r in db.execute(
                """SELECT a.position, a.selected_option, a.is_correct, q.subject, q.question_text,
                          q.option_a, q.option_b, q.option_c, q.option_d, q.correct_option, q.explanation
                     FROM quiz_answers a JOIN questions q ON q.id = a.question_id
                    WHERE a.attempt_id = ? ORDER BY a.position""", (attempt_id,)):
            review.append({
                "position": r["position"], "subject": r["subject"], "question": r["question_text"],
                "options": [("A", r["option_a"]), ("B", r["option_b"]), ("C", r["option_c"]), ("D", r["option_d"])],
                "selected": r["selected_option"], "correct": r["correct_option"],
                "is_correct": bool(r["is_correct"]), "explanation": r["explanation"],
            })
        headline, message = motivational_message(attempt["percentage"], bool(attempt["passed"]))
        cards, completed = build_level_cards(db, g.user["id"])
        next_card = None
        idx = LEVELS.index(attempt["level"])
        if attempt["passed"] and idx + 1 < len(LEVELS):
            next_card = cards[idx + 1]
        return render_template("result.html", attempt=attempt, review=review, headline=headline,
                               message=message, level_title=LEVEL_META[attempt["level"]]["title"],
                               next_card=next_card, completed=completed)

    @app.route("/final")
    @login_required
    def final():
        db = get_db()
        cards, completed = build_level_cards(db, g.user["id"])
        if not completed:
            flash("Pass all three levels to unlock the completion page.", "error")
            return redirect(url_for("levels"))
        total_attempts = db.execute(
            "SELECT COUNT(*) AS n FROM quiz_results WHERE user_id = ? AND status = 'completed'",
            (g.user["id"],)).fetchone()["n"]
        return render_template("final.html", levels=cards, total_attempts=total_attempts)

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
