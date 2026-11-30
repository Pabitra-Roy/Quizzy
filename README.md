# Quizzy – Computational Science Quiz Game

A locally runnable Flask quiz application covering Computational Science and Computer Science fundamentals.
Players register, log in, and work through **Easy → Medium → Hard**. Each level has **20 multiple-choice
questions** with a **20-second timer** per question, and **80%** is needed to pass and unlock the next level.

**Stack:** Python, Flask, SQLite, HTML5, CSS3, vanilla JavaScript, Werkzeug (password hashing).

## Features

- Registration (name, email, password, confirmation), secure login/logout, hashed passwords, session authentication, CSRF protection
- Dashboard with a **Start Quiz** button, level cards, best scores and attempt counts
- 60 questions (20 per level) across seven subjects, each with four options, one correct answer and an explanation
- 20-second countdown that resets for every question; expired questions are locked as *unanswered* and the quiz advances automatically
- Backend-calculated scores: correct / incorrect / unanswered counts and percentage
- 80% pass mark, level unlocking enforced on the server, unlimited retries, the 50 most recent completed attempts on the levels page, and retained best scores
- Per-attempt answer review with explanations, motivational messages, and a final completion page
- Automated test suite

### Question distribution (per level)

| Subject | Questions |
|---|---:|
| Programming Languages and Fundamentals | 4 |
| Computer Networks | 3 |
| Operating Systems | 3 |
| Computer Architecture and Organization | 2 |
| Data Structures and Algorithms | 3 |
| Database Management Systems | 3 |
| SQL | 2 |
| **Total** | **20** |

## Running on Windows

Requires Python 3.9 or newer (check with `python --version`). Open **Command Prompt** or **PowerShell** and run the
commands below from the folder that contains this README.

### 1. Create a virtual environment

```
python -m venv venv
```

### 2. Activate it

Command Prompt:

```
venv\Scripts\activate
```

PowerShell:

```
.\venv\Scripts\Activate.ps1
```

If PowerShell refuses with an execution-policy error, run
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first, then activate again.

### 3. Install dependencies

```
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example file:

```
copy .env.example .env
```

Generate a secret key:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

Open `.env` in a text editor and replace `change-me` with the generated value, e.g. `SECRET_KEY=3f9a...`.
Never share or commit `.env`. (If you skip this, the app generates a temporary random key, and you will simply be
logged out whenever the server restarts.)

### 5. Initialize the database

```
python -m database.init_db
```

This creates `instance\quiz.db` and inserts exactly 60 questions. It is safe to run again: questions are never
duplicated. (The app also runs this step automatically on start-up.)

### 6. Start the application

```
python app.py
```

Open **http://127.0.0.1:5000** in your browser, register an account and click **Start Quiz**.
Stop the server with `Ctrl+C`.

### 7. Run the automated tests

```
python -m unittest discover -s tests -v
```

Tests use a temporary database and never touch `instance\quiz.db`.

## How it works

- **Scoring** happens only on the server (`finalize_attempt` in `app.py`). A level is passed when
  `correct × 100 ≥ 80 × total`, so 16/20 (exactly 80%) passes and 15/20 does not.
- **Progression** is enforced in `start_quiz`: Medium requires a passed Easy, Hard requires a passed Medium. The
  `user_progress` table only ever improves (`passed` is never reset and the best score is kept), so a failed retry
  cannot remove earned progress. Every attempt stays in `quiz_results`.
- **Timer:** the 20-second countdown is stored on the server (`served_at`) the first time a question is delivered,
  so refreshing the page cannot reset it. The browser shows the countdown and sends an "unanswered" submission when
  it hits zero; the server independently locks any question whose time has run out (a 2-second allowance covers
  network latency for an answer sent right at the deadline).
- **No answer leaks:** the question API returns only the text and options. Correct answers and explanations appear
  only on the result page after the attempt is finished.
- **Duplicate protection:** answers are accepted only for the single currently open question, inside a
  `BEGIN IMMEDIATE` transaction, with a conditional `UPDATE ... WHERE answered_at IS NULL`. Repeated or stale
  submissions get HTTP 409 and are not counted. Attempts are finalised exactly once.
- **Resuming:** leaving mid-quiz and pressing *Resume* continues the same attempt; there is at most one unfinished
  attempt per user per level.

## Project structure

```
quizzy-flask/
    app.py                 Flask app factory, routes, quiz engine
    config.py              Configuration (reads .env / environment)
    requirements.txt
    .env.example
    database/
        db.py              Connection and transaction helpers
        init_db.py         Schema creation and idempotent question seeding
        questions_data.py  The 60-question bank
    templates/             base, register, login, index (dashboard), level, quiz, result, final, error
    static/css/style.css
    static/js/quiz.js      Timer, question rendering, answer submission
    tests/test_app.py
```

### Database tables

`users`, `questions`, `quiz_results` (one row per attempt), `quiz_answers` (the questions of each attempt, their
order, timing and submitted answers) and `user_progress` (per user and level: passed, best score, attempts).

## Notes and limitations

- Built for local use with Flask's development server. For a public deployment, use a production WSGI server, HTTPS
  (and set `SESSION_COOKIE_SECURE = True`), a permanent `SECRET_KEY`, and add login rate limiting.
- Times in the history table are shown in UTC.
- To add or edit questions, change `database/questions_data.py`. Keep the 20-per-level and subject counts, or the
  initialiser will refuse to run. Existing databases keep old question text; delete `instance\quiz.db` to rebuild.
