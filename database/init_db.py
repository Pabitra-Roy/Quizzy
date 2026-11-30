"""Create the SQLite schema and seed the 60-question bank.

Run from the project root:   python -m database.init_db

The script is idempotent: questions are inserted with INSERT OR IGNORE against
a UNIQUE(level, question_text) constraint, so re-running never duplicates them.
"""
import os
import sqlite3
from collections import Counter

from database.questions_data import EXPECTED_DISTRIBUTION, LEVELS, QUESTIONS

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL CHECK (length(name) BETWEEN 2 AND 80),
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS questions (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    level          TEXT NOT NULL CHECK (level IN ('easy', 'medium', 'hard')),
    subject        TEXT NOT NULL,
    question_text  TEXT NOT NULL,
    option_a       TEXT NOT NULL,
    option_b       TEXT NOT NULL,
    option_c       TEXT NOT NULL,
    option_d       TEXT NOT NULL,
    correct_option TEXT NOT NULL CHECK (correct_option IN ('A', 'B', 'C', 'D')),
    explanation    TEXT NOT NULL,
    UNIQUE (level, question_text)
);
CREATE INDEX IF NOT EXISTS idx_questions_level ON questions (level);

CREATE TABLE IF NOT EXISTS quiz_results (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    level            TEXT NOT NULL CHECK (level IN ('easy', 'medium', 'hard')),
    status           TEXT NOT NULL DEFAULT 'in_progress'
                     CHECK (status IN ('in_progress', 'completed')),
    total_questions  INTEGER NOT NULL DEFAULT 20 CHECK (total_questions > 0),
    correct_count    INTEGER NOT NULL DEFAULT 0 CHECK (correct_count >= 0),
    incorrect_count  INTEGER NOT NULL DEFAULT 0 CHECK (incorrect_count >= 0),
    unanswered_count INTEGER NOT NULL DEFAULT 0 CHECK (unanswered_count >= 0),
    percentage       REAL NOT NULL DEFAULT 0 CHECK (percentage BETWEEN 0 AND 100),
    passed           INTEGER NOT NULL DEFAULT 0 CHECK (passed IN (0, 1)),
    started_at       TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at     TEXT
);
CREATE INDEX IF NOT EXISTS idx_results_user_level ON quiz_results (user_id, level);
-- At most one unfinished attempt per user and level.
CREATE UNIQUE INDEX IF NOT EXISTS uq_one_active_attempt
    ON quiz_results (user_id, level) WHERE status = 'in_progress';

-- One row per question of an attempt: order, timing and the submitted answer.
CREATE TABLE IF NOT EXISTS quiz_answers (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id      INTEGER NOT NULL REFERENCES quiz_results (id) ON DELETE CASCADE,
    question_id     INTEGER NOT NULL REFERENCES questions (id),
    position        INTEGER NOT NULL CHECK (position BETWEEN 1 AND 20),
    selected_option TEXT CHECK (selected_option IN ('A', 'B', 'C', 'D')),
    is_correct      INTEGER NOT NULL DEFAULT 0 CHECK (is_correct IN (0, 1)),
    served_at       REAL,
    answered_at     REAL,
    UNIQUE (attempt_id, position),
    UNIQUE (attempt_id, question_id)
);
CREATE INDEX IF NOT EXISTS idx_answers_attempt ON quiz_answers (attempt_id);

CREATE TABLE IF NOT EXISTS user_progress (
    user_id         INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    level           TEXT NOT NULL CHECK (level IN ('easy', 'medium', 'hard')),
    passed          INTEGER NOT NULL DEFAULT 0 CHECK (passed IN (0, 1)),
    best_percentage REAL NOT NULL DEFAULT 0,
    best_correct    INTEGER NOT NULL DEFAULT 0,
    attempts        INTEGER NOT NULL DEFAULT 0,
    passed_at       TEXT,
    PRIMARY KEY (user_id, level)
);
"""

INSERT_QUESTION = """
INSERT OR IGNORE INTO questions
    (level, subject, question_text, option_a, option_b, option_c, option_d,
     correct_option, explanation)
VALUES
    (:level, :subject, :question_text, :option_a, :option_b, :option_c, :option_d,
     :correct_option, :explanation)
"""


def validate_question_bank(questions=QUESTIONS):
    """Raise ValueError if the bank violates the required structure."""
    if len(questions) != 60:
        raise ValueError(f"Expected 60 questions, found {len(questions)}")
    for level in LEVELS:
        subjects = Counter(q["subject"] for q in questions if q["level"] == level)
        if dict(subjects) != EXPECTED_DISTRIBUTION:
            raise ValueError(f"Subject distribution wrong for {level}: {dict(subjects)}")
    texts = {(q["level"], q["question_text"]) for q in questions}
    if len(texts) != len(questions):
        raise ValueError("Duplicate question text within a level")
    for q in questions:
        options = [q["option_a"], q["option_b"], q["option_c"], q["option_d"]]
        if len(set(options)) != 4 or not all(options):
            raise ValueError(f"Options must be four distinct non-empty strings: {q['question_text'][:40]}")
        if q["correct_option"] not in "ABCD" or len(q["correct_option"]) != 1:
            raise ValueError("Invalid correct option")
        if not q["explanation"].strip():
            raise ValueError("Missing explanation")


def init_db(db_path):
    """Create tables and seed questions. Returns the number of questions stored."""
    validate_question_bank()
    folder = os.path.dirname(os.path.abspath(db_path))
    os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(SCHEMA)
        conn.executemany(INSERT_QUESTION, QUESTIONS)
        conn.commit()
        return conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
    finally:
        conn.close()


def main():
    from config import Config

    count = init_db(Config.DATABASE)
    print(f"Database ready at {Config.DATABASE} ({count} questions).")


if __name__ == "__main__":
    main()
