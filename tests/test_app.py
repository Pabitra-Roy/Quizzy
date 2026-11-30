"""Automated tests. Run from the project root:  python -m unittest discover -s tests -v"""
import os
import re
import shutil
import sqlite3
import tempfile
import unittest
from collections import Counter

from werkzeug.security import check_password_hash

from app import create_app
from database.init_db import init_db
from database.questions_data import EXPECTED_DISTRIBUTION

PASSWORD = "Sup3rSecret!"


class BaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp, "test.db")
        self.app = create_app({"TESTING": True, "DATABASE": self.db_path, "SECRET_KEY": "test-secret-key"})
        self.client = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # ---- direct database access ----
    def q(self, sql, params=()):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(sql, params).fetchall()
            conn.commit()
            return rows
        finally:
            conn.close()

    def count(self, sql, params=()):
        return self.q(sql, params)[0][0]

    # ---- HTTP helpers ----
    @staticmethod
    def token(client):
        with client.session_transaction() as s:
            t = s.get("csrf_token")
        if t is None:
            client.get("/login")
            with client.session_transaction() as s:
                t = s["csrf_token"]
        return t

    def post(self, url, data=None, client=None):
        client = client or self.client
        payload = dict(data or {})
        payload["csrf_token"] = self.token(client)
        return client.post(url, data=payload)

    def register(self, email="ada@example.com", name="Ada Lovelace", password=PASSWORD, confirm=None, client=None):
        return self.post("/register", {"name": name, "email": email, "password": password,
                                       "confirm_password": password if confirm is None else confirm}, client)

    def login(self, email="ada@example.com", password=PASSWORD, client=None):
        return self.post("/login", {"email": email, "password": password}, client)

    def make_user(self, email="ada@example.com", client=None):
        client = client or self.client
        self.register(email=email, client=client)
        r = self.login(email=email, client=client)
        self.assertEqual(r.status_code, 302)
        return client

    def api_get(self, aid, client=None):
        return (client or self.client).get(f"/api/attempts/{aid}/question")

    def api_answer(self, aid, position, selected, client=None):
        client = client or self.client
        return client.post(f"/api/attempts/{aid}/answer", json={"position": position, "selected": selected},
                           headers={"X-CSRF-Token": self.token(client)})

    def start(self, level, client=None):
        r = self.post(f"/quiz/start/{level}", client=client)
        self.assertEqual(r.status_code, 302, r.get_data(as_text=True))
        m = re.search(r"/quiz/(\d+)$", r.headers["Location"])
        self.assertIsNotNone(m, f"unexpected redirect: {r.headers['Location']}")
        return int(m.group(1))

    def correct_option(self, aid, position):
        return self.q("SELECT q.correct_option FROM quiz_answers a JOIN questions q ON q.id = a.question_id "
                      "WHERE a.attempt_id = ? AND a.position = ?", (aid, position))[0][0]

    def play(self, aid, correct=20, wrong=0, unanswered=0, client=None):
        """Answer all 20 questions: first `correct` right, then `wrong` wrong, then `unanswered` skipped."""
        self.assertEqual(correct + wrong + unanswered, 20)
        last = None
        for pos in range(1, 21):
            data = self.api_get(aid, client).get_json()
            self.assertFalse(data["finished"])
            self.assertEqual(data["position"], pos)
            right = self.correct_option(aid, pos)
            if pos <= correct:
                choice = right
            elif pos <= correct + wrong:
                choice = next(c for c in "ABCD" if c != right)
            else:
                choice = None
            resp = self.api_answer(aid, pos, choice, client)
            self.assertEqual(resp.status_code, 200, resp.get_data(as_text=True))
            last = resp.get_json()
        self.assertTrue(last["finished"])
        return self.attempt(aid)

    def attempt(self, aid):
        return dict(self.q("SELECT * FROM quiz_results WHERE id = ?", (aid,))[0])

    def progress(self, level, email="ada@example.com"):
        return dict(self.q("SELECT p.* FROM user_progress p JOIN users u ON u.id = p.user_id "
                           "WHERE u.email = ? AND p.level = ?", (email, level))[0])

    def pass_level(self, level, client=None):
        return self.play(self.start(level, client), 20, client=client)


class DatabaseInitTests(BaseTest):
    def test_exactly_60_questions_and_idempotent(self):
        self.assertEqual(self.count("SELECT COUNT(*) FROM questions"), 60)
        init_db(self.db_path)
        init_db(self.db_path)
        self.assertEqual(self.count("SELECT COUNT(*) FROM questions"), 60)

    def test_20_questions_per_level_with_correct_subject_distribution(self):
        for level in ("easy", "medium", "hard"):
            self.assertEqual(self.count("SELECT COUNT(*) FROM questions WHERE level = ?", (level,)), 20)
            dist = Counter(r["subject"] for r in self.q("SELECT subject FROM questions WHERE level = ?", (level,)))
            self.assertEqual(dict(dist), EXPECTED_DISTRIBUTION)
        self.assertEqual(sum(EXPECTED_DISTRIBUTION.values()), 20)

    def test_every_question_is_well_formed(self):
        for r in self.q("SELECT * FROM questions"):
            options = [r["option_a"], r["option_b"], r["option_c"], r["option_d"]]
            self.assertEqual(len(set(options)), 4)
            self.assertTrue(all(o.strip() for o in options))
            self.assertIn(r["correct_option"], "ABCD")
            self.assertTrue(r["explanation"].strip())

    def test_required_tables_exist(self):
        names = {r["name"] for r in self.q("SELECT name FROM sqlite_master WHERE type = 'table'")}
        self.assertTrue({"users", "questions", "quiz_results", "user_progress"} <= names)


class AuthTests(BaseTest):
    def test_register_success_stores_hashed_password(self):
        r = self.register()
        self.assertEqual(r.status_code, 302)
        row = self.q("SELECT * FROM users WHERE email = ?", ("ada@example.com",))[0]
        self.assertNotEqual(row["password_hash"], PASSWORD)
        self.assertNotIn(PASSWORD, row["password_hash"])
        self.assertTrue(check_password_hash(row["password_hash"], PASSWORD))
        self.assertEqual(self.count("SELECT COUNT(*) FROM user_progress WHERE user_id = ?", (row["id"],)), 3)

    def test_register_validation_errors(self):
        self.assertEqual(self.register(confirm="Different1").status_code, 400)
        self.assertEqual(self.register(password="short1").status_code, 400)
        self.assertEqual(self.register(password="onlyletters").status_code, 400)
        self.assertEqual(self.register(email="not-an-email").status_code, 400)
        self.assertEqual(self.register(name="A").status_code, 400)
        self.assertEqual(self.count("SELECT COUNT(*) FROM users"), 0)

    def test_duplicate_email_rejected_case_insensitively(self):
        self.assertEqual(self.register().status_code, 302)
        r = self.register(email="ADA@example.com")
        self.assertEqual(r.status_code, 400)
        self.assertIn("already exists", r.get_data(as_text=True))
        self.assertEqual(self.count("SELECT COUNT(*) FROM users"), 1)

    def test_login_logout_flow(self):
        self.register()
        bad = self.login(password="WrongPass1")
        self.assertEqual(bad.status_code, 401)
        self.assertEqual(self.login(email="nobody@example.com").status_code, 401)
        self.assertEqual(self.client.get("/").status_code, 302)          # still logged out
        self.assertEqual(self.login().status_code, 302)
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Start Quiz", page.get_data(as_text=True))
        self.post("/logout")
        r = self.client.get("/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login", r.headers["Location"])

    def test_missing_csrf_token_is_rejected(self):
        r = self.client.post("/register", data={"name": "Ada", "email": "a@b.co", "password": PASSWORD,
                                                "confirm_password": PASSWORD})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.count("SELECT COUNT(*) FROM users"), 0)


class AccessControlTests(BaseTest):
    def test_anonymous_users_are_blocked(self):
        for url in ("/", "/levels", "/quiz/1", "/result/1", "/final"):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertIn("/login", r.headers["Location"])
        self.assertEqual(self.api_get(1).status_code, 401)
        self.assertEqual(self.api_answer(1, 1, "A").status_code, 401)
        r = self.post("/quiz/start/easy")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.count("SELECT COUNT(*) FROM quiz_results"), 0)

    def test_users_cannot_access_each_others_attempts(self):
        alice = self.make_user("alice@example.com")
        aid = self.start("easy", alice)
        self.play(aid, 20, client=alice)
        bob = self.make_user("bob@example.com", client=self.app.test_client())
        self.assertEqual(bob.get(f"/quiz/{aid}").status_code, 404)
        self.assertEqual(bob.get(f"/result/{aid}").status_code, 404)
        self.assertEqual(self.api_get(aid, bob).status_code, 404)
        self.assertEqual(self.api_answer(aid, 1, "A", bob).status_code, 404)

    def test_invalid_level_returns_404(self):
        self.make_user()
        self.assertEqual(self.post("/quiz/start/impossible").status_code, 404)

    def test_final_page_requires_completion(self):
        self.make_user()
        r = self.client.get("/final")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/levels", r.headers["Location"])


class QuizDeliveryTests(BaseTest):
    def test_answers_are_not_sent_to_the_browser(self):
        self.make_user()
        aid = self.start("easy")
        page = self.client.get(f"/quiz/{aid}").get_data(as_text=True)
        data = self.api_get(aid).get_json()
        self.assertEqual(set(data["options"]), {"A", "B", "C", "D"})
        for forbidden in ("correct_option", "explanation", "correct"):
            self.assertNotIn(forbidden, data)
        expl = self.q("SELECT explanation FROM questions WHERE level = 'easy' LIMIT 3")
        for e in expl:
            self.assertNotIn(e["explanation"], page)
        self.assertEqual(data["seconds_total"], 20)
        self.assertLessEqual(data["seconds_remaining"], 20)
        self.assertGreater(data["seconds_remaining"], 18)

    def test_attempt_contains_20_unique_questions_of_the_level(self):
        self.make_user()
        aid = self.start("easy")
        rows = self.q("SELECT q.level, a.question_id FROM quiz_answers a JOIN questions q ON q.id = a.question_id "
                      "WHERE a.attempt_id = ?", (aid,))
        self.assertEqual(len(rows), 20)
        self.assertEqual({r["level"] for r in rows}, {"easy"})
        self.assertEqual(len({r["question_id"] for r in rows}), 20)

    def test_starting_twice_resumes_the_same_attempt(self):
        self.make_user()
        first = self.start("easy")
        second = self.start("easy")
        self.assertEqual(first, second)
        self.assertEqual(self.count("SELECT COUNT(*) FROM quiz_results WHERE status = 'in_progress'"), 1)

    def test_result_page_shows_explanations_after_completion(self):
        self.make_user()
        aid = self.start("easy")
        self.assertIn(f"/quiz/{aid}", self.client.get(f"/result/{aid}").headers["Location"])  # not finished
        self.play(aid, 20)
        html = self.client.get(f"/result/{aid}").get_data(as_text=True)
        self.assertIn("Explanation", html)
        self.assertIn("Flawless", html)


class ScoringTests(BaseTest):
    def test_perfect_score(self):
        self.make_user()
        a = self.pass_level("easy")
        self.assertEqual((a["correct_count"], a["incorrect_count"], a["unanswered_count"]), (20, 0, 0))
        self.assertEqual(a["percentage"], 100.0)
        self.assertEqual((a["passed"], a["status"]), (1, "completed"))

    def test_exactly_80_percent_passes(self):
        self.make_user()
        a = self.play(self.start("easy"), correct=16, wrong=4)
        self.assertEqual((a["correct_count"], a["incorrect_count"], a["unanswered_count"]), (16, 4, 0))
        self.assertEqual(a["percentage"], 80.0)
        self.assertEqual(a["passed"], 1)

    def test_75_percent_fails(self):
        self.make_user()
        a = self.play(self.start("easy"), correct=15, wrong=5)
        self.assertEqual(a["percentage"], 75.0)
        self.assertEqual(a["passed"], 0)

    def test_counts_include_unanswered(self):
        self.make_user()
        a = self.play(self.start("easy"), correct=10, wrong=5, unanswered=5)
        self.assertEqual((a["correct_count"], a["incorrect_count"], a["unanswered_count"]), (10, 5, 5))
        self.assertEqual(a["percentage"], 50.0)
        self.assertEqual(a["passed"], 0)


class ProgressionTests(BaseTest):
    def test_levels_unlock_in_order_and_final_page_opens(self):
        self.make_user()
        for level in ("medium", "hard"):
            r = self.post(f"/quiz/start/{level}")
            self.assertEqual(r.status_code, 302)
            self.assertIn("/levels", r.headers["Location"])
        self.assertEqual(self.count("SELECT COUNT(*) FROM quiz_results"), 0)

        self.pass_level("easy")
        self.assertIn("/levels", self.post("/quiz/start/hard").headers["Location"])  # hard still locked
        self.assertEqual(self.count("SELECT COUNT(*) FROM quiz_results WHERE level = 'hard'"), 0)

        self.pass_level("medium")
        self.assertEqual(self.client.get("/final").status_code, 302)  # not complete yet
        self.pass_level("hard")

        final = self.client.get("/final")
        self.assertEqual(final.status_code, 200)
        self.assertIn("Congratulations", final.get_data(as_text=True))
        for level in ("easy", "medium", "hard"):
            self.assertEqual(self.progress(level)["passed"], 1)

    def test_failed_level_can_be_retried_and_history_is_kept(self):
        self.make_user()
        first = self.play(self.start("easy"), correct=10, wrong=10)
        self.assertEqual(first["passed"], 0)
        self.assertEqual(self.progress("easy")["passed"], 0)
        self.assertIn("/levels", self.post("/quiz/start/medium").headers["Location"])  # medium still locked
        self.assertEqual(self.count("SELECT COUNT(*) FROM quiz_results WHERE level = 'medium'"), 0)

        second_id = self.start("easy")
        self.assertNotEqual(second_id, first["id"])
        second = self.play(second_id, 20)
        self.assertEqual(second["passed"], 1)
        self.assertEqual(self.count("SELECT COUNT(*) FROM quiz_results WHERE level = 'easy'"), 2)
        self.assertEqual(self.progress("easy")["passed"], 1)
        self.assertEqual(self.progress("easy")["attempts"], 2)

    def test_failed_retry_does_not_remove_earned_progress(self):
        self.make_user()
        self.pass_level("easy")
        self.play(self.start("easy"), correct=5, wrong=15)          # failed replay of a passed level
        p = self.progress("easy")
        self.assertEqual(p["passed"], 1)
        self.assertEqual(p["best_percentage"], 100.0)
        self.assertEqual(p["attempts"], 2)
        self.assertEqual(self.count("SELECT COUNT(*) FROM quiz_results WHERE level = 'easy'"), 2)
        self.assertEqual(self.post("/quiz/start/medium").status_code, 302)
        self.assertEqual(self.count("SELECT COUNT(*) FROM quiz_results WHERE level = 'medium'"), 1)

    def test_progress_persists_after_logout_and_login(self):
        self.make_user()
        self.pass_level("easy")
        self.post("/logout")
        self.assertEqual(self.client.get("/levels").status_code, 302)
        self.assertEqual(self.login().status_code, 302)
        page = self.client.get("/levels").get_data(as_text=True)
        self.assertIn("Passed", page)
        self.assertIn("Attempt history", page)
        medium = self.start("medium")
        self.assertGreater(medium, 0)
        self.assertEqual(self.progress("easy")["passed"], 1)


class TimerAndDuplicateTests(BaseTest):
    def age_question(self, aid, position, seconds):
        self.q("UPDATE quiz_answers SET served_at = served_at - ? WHERE attempt_id = ? AND position = ?",
               (seconds, aid, position))

    def answer_row(self, aid, position):
        return dict(self.q("SELECT * FROM quiz_answers WHERE attempt_id = ? AND position = ?", (aid, position))[0])

    def test_expired_question_becomes_unanswered_and_quiz_advances(self):
        self.make_user()
        aid = self.start("easy")
        self.assertEqual(self.api_get(aid).get_json()["position"], 1)
        self.age_question(aid, 1, 30)
        nxt = self.api_get(aid).get_json()
        self.assertEqual(nxt["position"], 2)
        self.assertGreater(nxt["seconds_remaining"], 18)           # timer reset for the new question
        row = self.answer_row(aid, 1)
        self.assertIsNone(row["selected_option"])
        self.assertEqual(row["is_correct"], 0)
        self.assertIsNotNone(row["answered_at"])

    def test_late_answer_is_rejected_and_not_scored(self):
        self.make_user()
        aid = self.start("easy")
        self.api_get(aid)
        right = self.correct_option(aid, 1)
        self.age_question(aid, 1, 30)
        r = self.api_answer(aid, 1, right)
        self.assertEqual(r.status_code, 409)
        self.assertFalse(r.get_json()["recorded"])
        row = self.answer_row(aid, 1)
        self.assertIsNone(row["selected_option"])
        self.assertEqual(row["is_correct"], 0)

    def test_client_timeout_records_unanswered(self):
        self.make_user()
        aid = self.start("easy")
        self.api_get(aid)
        r = self.api_answer(aid, 1, None)
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.get_json()["recorded"])
        row = self.answer_row(aid, 1)
        self.assertIsNone(row["selected_option"])
        self.assertEqual(row["is_correct"], 0)

    def test_page_refresh_does_not_reset_the_timer(self):
        self.make_user()
        aid = self.start("easy")
        self.api_get(aid)
        self.age_question(aid, 1, 12)
        data = self.api_get(aid).get_json()
        self.assertEqual(data["position"], 1)
        self.assertLess(data["seconds_remaining"], 9)

    def test_duplicate_submission_is_counted_once(self):
        self.make_user()
        aid = self.start("easy")
        self.api_get(aid)
        right = self.correct_option(aid, 1)
        self.assertEqual(self.api_answer(aid, 1, right).status_code, 200)
        dup = self.api_answer(aid, 1, right)
        self.assertEqual(dup.status_code, 409)
        self.assertEqual(self.count("SELECT COUNT(*) FROM quiz_answers WHERE attempt_id = ? AND answered_at IS NOT NULL",
                                    (aid,)), 1)
        self.assertEqual(self.count("SELECT SUM(is_correct) FROM quiz_answers WHERE attempt_id = ?", (aid,)), 1)

    def test_answering_wrong_or_unserved_position_is_rejected(self):
        self.make_user()
        aid = self.start("easy")
        self.api_get(aid)
        self.assertEqual(self.api_answer(aid, 5, "A").status_code, 409)
        self.assertEqual(self.count("SELECT COUNT(*) FROM quiz_answers WHERE attempt_id = ? AND answered_at IS NOT NULL",
                                    (aid,)), 0)
        self.assertEqual(self.api_answer(aid, 1, "Z").status_code, 400)
        self.assertEqual(self.api_answer(aid, "1", "A").status_code, 400)

    def test_cannot_answer_a_completed_attempt(self):
        self.make_user()
        aid = self.start("easy")
        before = self.play(aid, correct=10, wrong=10)
        r = self.api_answer(aid, 1, self.correct_option(aid, 1))
        self.assertEqual(r.status_code, 409)
        self.assertEqual(self.attempt(aid), before)
        self.assertEqual(self.progress("easy")["attempts"], 1)

    def test_all_questions_timing_out_completes_with_zero_score(self):
        self.make_user()
        aid = self.start("easy")
        for pos in range(1, 21):
            self.api_get(aid)
            self.age_question(aid, pos, 30)
        data = self.api_get(aid).get_json()
        self.assertTrue(data["finished"])
        a = self.attempt(aid)
        self.assertEqual((a["status"], a["correct_count"], a["unanswered_count"], a["passed"]),
                         ("completed", 0, 20, 0))
        self.assertEqual(self.progress("easy")["attempts"], 1)


if __name__ == "__main__":
    unittest.main()
