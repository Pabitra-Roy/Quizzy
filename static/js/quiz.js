(function () {
  "use strict";

  var root = document.getElementById("quiz-root");
  if (!root) { return; }

  var questionUrl = root.dataset.questionUrl;
  var answerUrl = root.dataset.answerUrl;
  var loginUrl = root.dataset.loginUrl;
  var csrf = root.dataset.csrf;

  var els = {
    progressLabel: document.getElementById("progress-label"),
    progressBar: document.getElementById("progress-bar"),
    timerText: document.getElementById("timer-text"),
    timerBar: document.getElementById("timer-bar"),
    subject: document.getElementById("subject"),
    text: document.getElementById("question-text"),
    options: document.getElementById("options"),
    status: document.getElementById("status")
  };

  var current = null;      // question currently on screen
  var deadline = 0;        // performance.now() value at which the countdown ends
  var tickId = null;
  var submitting = false;  // guards against double clicks / double timeout
  var buttons = {};

  function setStatus(msg) { els.status.textContent = msg || ""; }

  function stopTimer() {
    if (tickId !== null) { clearInterval(tickId); tickId = null; }
  }

  function renderQuestionText(text) {
    els.text.textContent = "";
    text.split("```").forEach(function (part, i) {
      if (i % 2 === 1) {
        var pre = document.createElement("pre");
        var code = document.createElement("code");
        code.textContent = part.replace(/^\n+|\n+$/g, "");
        pre.appendChild(code);
        els.text.appendChild(pre);
      } else if (part.trim()) {
        var p = document.createElement("p");
        p.textContent = part.trim();
        els.text.appendChild(p);
      }
    });
  }

  function render(q) {
    current = q;
    submitting = false;
    buttons = {};
    els.progressLabel.textContent = "Question " + q.position + " of " + q.total;
    els.progressBar.style.width = (((q.position - 1) / q.total) * 100) + "%";
    els.subject.textContent = q.subject;
    renderQuestionText(q.question);
    els.options.textContent = "";
    ["A", "B", "C", "D"].forEach(function (letter) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "option";
      var l = document.createElement("span");
      l.className = "letter";
      l.textContent = letter;
      var t = document.createElement("span");
      t.textContent = q.options[letter];
      btn.appendChild(l);
      btn.appendChild(t);
      btn.addEventListener("click", function () { submit(letter); });
      els.options.appendChild(btn);
      buttons[letter] = btn;
    });
    setStatus("");
    startTimer(q.seconds_remaining, q.seconds_total);
  }

  function startTimer(remaining, total) {
    stopTimer();
    deadline = performance.now() + remaining * 1000;
    function tick() {
      var left = (deadline - performance.now()) / 1000;
      if (left <= 0) {
        paintTimer(0, total);
        stopTimer();
        submit(null); // time is up: record as unanswered and move on
        return;
      }
      paintTimer(left, total);
    }
    tick();
    if (!submitting) { tickId = setInterval(tick, 100); }
  }

  function paintTimer(left, total) {
    els.timerText.textContent = String(Math.ceil(left));
    els.timerText.classList.toggle("danger", left <= 5);
    els.timerBar.style.width = Math.max(0, (left / total) * 100) + "%";
    els.timerBar.className = left <= 5 ? "danger" : (left <= 10 ? "warn" : "");
  }

  function lockOptions(selectedLetter) {
    Object.keys(buttons).forEach(function (k) {
      buttons[k].disabled = true;
      if (k === selectedLetter) { buttons[k].classList.add("selected"); }
    });
  }

  async function loadQuestion() {
    try {
      var res = await fetch(questionUrl, { headers: { "Accept": "application/json" }, credentials: "same-origin" });
      if (res.status === 401) { window.location.href = loginUrl; return; }
      var data = await res.json();
      if (data.finished && data.redirect) { window.location.href = data.redirect; return; }
      if (!res.ok) { throw new Error(data.error || "Could not load the question."); }
      render(data);
    } catch (err) {
      setStatus("Connection problem. Retrying…");
      setTimeout(loadQuestion, 1500);
    }
  }

  async function submit(selected) {
    if (submitting || !current) { return; } // duplicate click or duplicate timeout
    submitting = true;
    stopTimer();
    lockOptions(selected);
    setStatus(selected === null ? "Time’s up! Moving on…" : "Answer saved. Next question…");
    try {
      var res = await fetch(answerUrl, {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
        body: JSON.stringify({ position: current.position, selected: selected })
      });
      if (res.status === 401) { window.location.href = loginUrl; return; }
      var data = await res.json().catch(function () { return {}; });
      if (data.finished && data.redirect) { window.location.href = data.redirect; return; }
    } catch (err) {
      setStatus("Connection problem. Reloading the question…");
      await new Promise(function (r) { setTimeout(r, 1200); });
    }
    // Whether the answer was recorded or rejected (409), the server decides what comes next.
    current = null;
    loadQuestion();
  }

  document.addEventListener("keydown", function (e) {
    if (submitting || !current || e.ctrlKey || e.metaKey || e.altKey) { return; }
    var map = { "1": "A", "2": "B", "3": "C", "4": "D", "a": "A", "b": "B", "c": "C", "d": "D" };
    var letter = map[e.key.toLowerCase()];
    if (letter) { submit(letter); }
  });

  loadQuestion();
})();
