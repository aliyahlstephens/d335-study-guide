import { useEffect, useMemo, useState } from "react";
import CodeMirror from "@uiw/react-codemirror";
import { python } from "@codemirror/lang-python";
import { HighlightStyle, syntaxHighlighting } from "@codemirror/language";
import { oneDark } from "@codemirror/theme-one-dark";
import { EditorView } from "@codemirror/view";
import { tags } from "@lezer/highlight";
import bank from "./data/questions.json";
import CoverPage from "./components/CoverPage.jsx";
import ExamResults from "./components/ExamResults.jsx";
import { InlineDiff, VisibleText, matchPercent } from "./components/DiffView.jsx";
import { onPythonReady, preloadPython, pythonIsReady, runPythonCases } from "./runner.js";

const STARTER = `# main.py
# Match the output exactly, including spaces, capitalization, and newlines.
`;

const extensions = [python()];

const hintChrome = EditorView.theme({
  "&": { backgroundColor: "#1c1810" },
  ".cm-gutters": { backgroundColor: "#1c1810", border: "none" },
  ".cm-activeLine": { backgroundColor: "rgba(245, 158, 11, 0.08)" },
  ".cm-activeLineGutter": { backgroundColor: "transparent" },
});

const hintComments = syntaxHighlighting(
  HighlightStyle.define([{ tag: tags.comment, color: "#8b95a7", fontStyle: "italic" }], { themeType: "dark" }),
);

const hintExtensions = [python(), hintChrome, hintComments, EditorView.editable.of(false)];

function loadJson(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function shuffle(items) {
  const copy = [...items];
  for (let index = copy.length - 1; index > 0; index -= 1) {
    const swap = Math.floor(Math.random() * (index + 1));
    [copy[index], copy[swap]] = [copy[swap], copy[index]];
  }
  return copy;
}

function buildExam(questions) {
  const ids = [...new Set(questions.map((item) => item.archetype))].sort((a, b) => a - b);
  return ids.map((archetypeId) => {
    const pool = questions.filter((item) => item.archetype === archetypeId);
    return pool[Math.floor(Math.random() * pool.length)];
  });
}

const EXAM_LIMIT_MS = 120 * 60 * 1000;
const AMBER_REMAINING_MS = 15 * 60 * 1000;
const RED_REMAINING_MS = 5 * 60 * 1000;

function loadProgress() {
  const stored = loadJson("d335-progress", null);
  if (stored && typeof stored === "object" && !Array.isArray(stored)) return stored;
  const legacy = loadJson("d335-completed", []);
  const migrated = {};
  if (Array.isArray(legacy)) {
    for (const id of legacy) migrated[id] = "completed";
  }
  return migrated;
}

function archetypeMark(stats) {
  if (!stats || stats.solved === 0) return "";
  if (stats.mastered === stats.total) return "★";
  if (stats.solved === stats.total) return "✓";
  return `${stats.solved}/${stats.total}`;
}

function formatClock(ms) {
  const totalSeconds = Math.max(0, Math.floor(ms / 1000));
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;
  return [hours, minutes, seconds].map((part) => String(part).padStart(2, "0")).join(":");
}

function EyeIcon({ off }) {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      {off ? (
        <>
          <path d="M3 3l18 18" strokeLinecap="round" />
          <path d="M10.6 10.6a2 2 0 002.8 2.8" strokeLinecap="round" />
          <path d="M9.9 5.1A10.8 10.8 0 0121 12c-.6.9-1.4 1.8-2.3 2.6M6.1 6.1C4.2 7.4 2.7 9.3 2 12c1.5 3.5 5.2 6 10 6 1.6 0 3.1-.3 4.4-.9" strokeLinecap="round" />
        </>
      ) : (
        <>
          <path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12z" />
          <circle cx="12" cy="12" r="2.5" />
        </>
      )}
    </svg>
  );
}

function fileMap(question, test) {
  const files = {};
  for (const file of question.files || []) files[file.name] = file.content;
  if (test?.files) Object.assign(files, test.files);
  return files;
}

export default function App() {
  const questions = bank.questions;
  const archetypes = bank.archetypes;
  const byId = useMemo(() => Object.fromEntries(questions.map((item) => [item.id, item])), [questions]);

  const [screen, setScreen] = useState("cover");
  const [examQuestions, setExamQuestions] = useState([]);
  const [examIndex, setExamIndex] = useState(0);
  const [examStatus, setExamStatus] = useState([]);
  const [mode, setMode] = useState("topic");
  const [archetypeId, setArchetypeId] = useState(1);
  const [topicIndex, setTopicIndex] = useState(0);
  const [order, setOrder] = useState([]);
  const [cursor, setCursor] = useState(0);
  const [skipCompleted, setSkipCompleted] = useState(true);
  const [progress, setProgress] = useState(loadProgress);
  const [hintsUsed, setHintsUsed] = useState(false);
  const [timerEnabled, setTimerEnabled] = useState(() => loadJson("d335-oa-timer", false) === true);
  const [examTimerOn, setExamTimerOn] = useState(false);
  const [deadline, setDeadline] = useState(null);
  const [now, setNow] = useState(() => Date.now());
  const [clockVisible, setClockVisible] = useState(true);
  const [timeUp, setTimeUp] = useState(false);
  const [drafts, setDrafts] = useState(() => loadJson("d335-drafts", {}));
  const [stdinDrafts, setStdinDrafts] = useState(() => loadJson("d335-stdin", {}));
  const [hintCount, setHintCount] = useState(0);
  const [hintsOpen, setHintsOpen] = useState(false);
  const [teachOpen, setTeachOpen] = useState(false);
  const [fileTab, setFileTab] = useState(0);
  const [running, setRunning] = useState(false);
  const [runtimeReady, setRuntimeReady] = useState(pythonIsReady());
  const [runError, setRunError] = useState("");
  const [consoleResult, setConsoleResult] = useState(null);
  const [testResults, setTestResults] = useState(null);

  useEffect(() => {
    const stop = onPythonReady(setRuntimeReady);
    preloadPython().catch((error) => setRunError(error.message || String(error)));
    return stop;
  }, []);

  useEffect(() => {
    const stored = sessionStorage.getItem("d335-order");
    if (stored) {
      const parsed = JSON.parse(stored);
      if (parsed.length === questions.length) {
        setOrder(parsed);
        return;
      }
    }
    const next = shuffle(questions.map((item) => item.id));
    sessionStorage.setItem("d335-order", JSON.stringify(next));
    setOrder(next);
  }, [questions]);

  useEffect(() => {
    localStorage.setItem("d335-progress", JSON.stringify(progress));
    localStorage.setItem("d335-completed", JSON.stringify(Object.keys(progress)));
  }, [progress]);

  useEffect(() => {
    localStorage.setItem("d335-oa-timer", JSON.stringify(timerEnabled));
  }, [timerEnabled]);

  useEffect(() => {
    if (!examTimerOn || !deadline) return undefined;
    const timer = setInterval(() => setNow(Date.now()), 250);
    return () => clearInterval(timer);
  }, [examTimerOn, deadline]);

  useEffect(() => {
    if (!examTimerOn || !deadline || screen !== "exam") return;
    if (now >= deadline) {
      setExamTimerOn(false);
      setTimeUp(true);
      setScreen("results");
    }
  }, [now, examTimerOn, deadline, screen]);

  useEffect(() => {
    localStorage.setItem("d335-drafts", JSON.stringify(drafts));
  }, [drafts]);

  useEffect(() => {
    localStorage.setItem("d335-stdin", JSON.stringify(stdinDrafts));
  }, [stdinDrafts]);

  const completed = useMemo(() => new Set(Object.keys(progress)), [progress]);

  const archetypeProgress = useMemo(() => {
    const stats = {};
    for (const item of archetypes) {
      const group = questions.filter((entry) => entry.archetype === item.id);
      stats[item.id] = {
        total: group.length,
        solved: group.filter((entry) => progress[entry.id]).length,
        mastered: group.filter((entry) => progress[entry.id] === "mastered").length,
      };
    }
    return stats;
  }, [archetypes, questions, progress]);

  const masteredArchetypeCount = archetypes.filter((item) => {
    const stats = archetypeProgress[item.id];
    return stats && stats.total > 0 && stats.mastered === stats.total;
  }).length;

  const topicQuestions = useMemo(
    () => questions.filter((item) => item.archetype === archetypeId),
    [questions, archetypeId],
  );

  const question =
    screen === "exam" ? examQuestions[examIndex] : mode === "topic" ? topicQuestions[topicIndex] : byId[order[cursor]];
  const archetype = archetypes.find((item) => item.id === question?.archetype);

  useEffect(() => {
    setHintCount(0);
    setHintsUsed(false);
    setHintsOpen(false);
    setFileTab(0);
    setConsoleResult(null);
    setTestResults(null);
    setRunError("");
  }, [question?.id]);

  useEffect(() => {
    function onKey(event) {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
        event.preventDefault();
        if ((screen === "practice" || screen === "exam") && question) run();
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  function startExam() {
    const next = buildExam(questions);
    setExamQuestions(next);
    setExamIndex(0);
    setExamStatus(next.map(() => "unanswered"));
    setTimeUp(false);
    setClockVisible(true);
    if (timerEnabled) {
      setExamTimerOn(true);
      setDeadline(Date.now() + EXAM_LIMIT_MS);
      setNow(Date.now());
    } else {
      setExamTimerOn(false);
      setDeadline(null);
    }
    setScreen("exam");
  }

  function resetProgress() {
    const confirmed = window.confirm("Reset all saved progress on this browser? Solved and mastered variations will be cleared.");
    if (!confirmed) return;
    setProgress({});
  }

  function openPractice() {
    setMode("topic");
    setScreen("practice");
  }

  if (screen === "cover") {
    return (
      <CoverPage
        onStartExam={startExam}
        onPracticeTopic={openPractice}
        pythonReady={runtimeReady}
        solvedCount={completed.size}
        totalCount={questions.length}
        masteredArchetypes={masteredArchetypeCount}
        archetypeCount={archetypes.length}
        timerEnabled={timerEnabled}
        onToggleTimer={setTimerEnabled}
      />
    );
  }

  if (screen === "results") {
    return (
      <ExamResults
        questions={examQuestions}
        statuses={examStatus}
        archetypes={archetypes}
        onRetake={startExam}
        onCover={() => setScreen("cover")}
        onReview={(index) => {
          setExamIndex(index);
          setScreen("exam");
        }}
        timeUp={timeUp}
      />
    );
  }

  if (!question) {
    return <div className="grid h-full place-items-center text-slate-400">Loading question bank…</div>;
  }

  const code = drafts[question.id] ?? STARTER;
  const stdin = stdinDrafts[question.id] ?? question.stdin;
  const revealed = question.hintLines.slice(0, hintCount);
  const remaining = questions.filter((item) => !completed.has(item.id)).length;

  function setCode(value) {
    setDrafts((current) => ({ ...current, [question.id]: value }));
  }

  function setStdin(value) {
    setStdinDrafts((current) => ({ ...current, [question.id]: value }));
  }

  function revealHint() {
    setHintsUsed(true);
    setHintsOpen(true);
    setHintCount((count) => Math.min(question.hintLines.length, count + 1));
  }

  function hideHints() {
    setHintsOpen(false);
    setHintCount(0);
  }

  function goNextRandom() {
    if (!order.length) return;
    const candidates = order
      .map((id, index) => ({ id, index }))
      .filter((item) => !skipCompleted || !completed.has(item.id));
    const upcoming = candidates.find((item) => item.index > cursor) || candidates[0];
    if (upcoming) setCursor(upcoming.index);
  }

  async function run() {
    if (running) return;
    setRunning(true);
    setRunError("");
    setConsoleResult(null);
    setTestResults(null);
    const cases = [
      { name: "__console__", stdin, files: fileMap(question) },
      ...question.tests.map((test) => ({
        name: test.name,
        stdin: test.stdin,
        files: fileMap(question, test),
      })),
    ];
    try {
      const results = await runPythonCases(code, cases);
      const [consoleCase, ...graded] = results;
      setConsoleResult(consoleCase);
      const gradedWithExpected = graded.map((result, index) => {
        const test = question.tests[index];
        const actual = result.output || "";
        const passed = !result.error && actual === test.expected;
        return {
          ...test,
          output: actual,
          error: result.error,
          passed,
          percent: matchPercent(test.expected, actual),
        };
      });
      setTestResults(gradedWithExpected);
      const allPassed = gradedWithExpected.length > 0 && gradedWithExpected.every((item) => item.passed);
      if (allPassed) {
        const nextStatus = hintsUsed ? "completed" : "mastered";
        setProgress((current) => {
          if (current[question.id] === "mastered") return current;
          if (current[question.id] === nextStatus) return current;
          return { ...current, [question.id]: nextStatus };
        });
      }
      if (screen === "exam") {
        setExamStatus((current) => {
          const next = [...current];
          next[examIndex] = allPassed ? "passing" : "attempted";
          return next;
        });
      }
    } catch (error) {
      setRunError(error.message || String(error));
    } finally {
      setRunning(false);
    }
  }

  const passedCount = testResults ? testResults.filter((item) => item.passed).length : 0;
  const overall = testResults
    ? Math.round((testResults.reduce((sum, item) => sum + item.percent, 0) / testResults.length) * 10) / 10
    : 0;

  return (
    <div className="flex min-h-full flex-col bg-[#0c1016] text-[#e7edf5] md:h-full">
      <header className="flex flex-wrap items-center gap-2 border-b border-[#273140] bg-[#121820] px-3 py-2">
        <div className="mr-2">
          <div className="text-sm font-semibold tracking-wide">D335 Python Sandbox</div>
          <div className="text-[11px] text-slate-400">
            {screen === "exam" ? `Practice test · question ${examIndex + 1} of ${examQuestions.length}` : "Chapter 30 practice patterns · local Pyodide"}
          </div>
        </div>
        <button
          className="rounded border border-[#314052] px-2 py-2 text-xs md:py-1"
          onClick={() => {
            setExamTimerOn(false);
            setScreen("cover");
          }}
        >
          Back to cover page
        </button>
        {screen === "exam" ? (
          <>
            <div className="flex w-full gap-1 overflow-x-auto md:w-auto md:flex-wrap md:overflow-visible">
              {examQuestions.map((item, index) => {
                const status = examStatus[index] || "unanswered";
                const tone =
                  status === "passing"
                    ? "bg-emerald-700 text-emerald-50"
                    : status === "attempted"
                      ? "bg-amber-700 text-amber-50"
                      : "bg-[#1b2430] text-slate-300";
                return (
                  <button
                    key={`${item.id}-${index}`}
                    title={`${status}: ${item.title}`}
                    className={`shrink-0 rounded px-2 py-2 text-[11px] md:px-1.5 md:py-0.5 ${tone} ${index === examIndex ? "ring-1 ring-amber-200" : ""}`}
                    onClick={() => setExamIndex(index)}
                  >
                    Q{index + 1}
                  </button>
                );
              })}
            </div>
            <button
              className="rounded border border-[#314052] px-2 py-2 text-xs md:py-1"
              onClick={() => setExamIndex((index) => Math.max(0, index - 1))}
            >
              Previous
            </button>
            <button
              className="rounded border border-[#314052] px-2 py-2 text-xs md:py-1"
              onClick={() => setExamIndex((index) => Math.min(examQuestions.length - 1, index + 1))}
            >
              Next
            </button>
            <button
              className="rounded bg-amber-600 px-2 py-2 text-xs font-medium text-amber-950 md:py-1"
              onClick={() => {
                setExamTimerOn(false);
                setScreen("results");
              }}
            >
              Submit exam
            </button>
            {examTimerOn && deadline && (
              <div className="flex items-center gap-1">
                {clockVisible && (
                  <span
                    className={`rounded px-2 py-1 font-mono text-xs ${
                      deadline - now < RED_REMAINING_MS
                        ? "bg-rose-950/70 text-rose-200"
                        : deadline - now < AMBER_REMAINING_MS
                          ? "bg-amber-950/70 text-amber-200"
                          : "bg-[#1b2836] text-slate-300"
                    }`}
                  >
                    {formatClock(deadline - now)}
                  </span>
                )}
                <button
                  className="rounded border border-[#314052] p-1 text-slate-300"
                  aria-label={clockVisible ? "Hide clock" : "Show clock"}
                  title={clockVisible ? "Hide clock" : "Show clock"}
                  onClick={() => setClockVisible((visible) => !visible)}
                >
                  <EyeIcon off={clockVisible} />
                </button>
              </div>
            )}
            <span className="text-[11px] text-slate-500">
              <span className="text-slate-300">Q</span> unanswered
              <span className="mx-1 text-amber-300">Q</span> attempted
              <span className="mx-1 text-emerald-300">Q</span> passing
            </span>
          </>
        ) : (
          <div className="flex rounded-md border border-[#314052] p-0.5 text-xs">
            <button
              className={`rounded px-2 py-1 ${mode === "random" ? "bg-[#2a3848]" : "text-slate-400"}`}
              onClick={() => setMode("random")}
            >
              Random practice
            </button>
            <button
              className={`rounded px-2 py-1 ${mode === "topic" ? "bg-[#2a3848]" : "text-slate-400"}`}
              onClick={() => setMode("topic")}
            >
              Topic filter
            </button>
          </div>
        )}
        {screen === "practice" && mode === "random" ? (
          <>
            <button className="rounded border border-[#314052] px-2 py-1 text-xs" onClick={goNextRandom}>
              Next remaining
            </button>
            <label className="flex items-center gap-1 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={skipCompleted}
                onChange={(event) => setSkipCompleted(event.target.checked)}
              />
              Skip completed
            </label>
          </>
        ) : screen === "practice" ? (
          <>
            <select
              className="w-full max-w-full rounded border border-[#314052] bg-[#0e141c] px-2 py-2 text-base md:w-auto md:max-w-xs md:py-1 md:text-xs"
              value={archetypeId}
              onChange={(event) => {
                setArchetypeId(Number(event.target.value));
                setTopicIndex(0);
              }}
            >
              {archetypes.map((item) => {
                const stats = archetypeProgress[item.id];
                const mark = archetypeMark(stats);
                return (
                  <option key={item.id} value={item.id}>
                    {item.id}. {item.name}
                    {mark ? ` ${mark}` : ""}
                  </option>
                );
              })}
            </select>
            <button
              className="rounded border border-[#314052] px-2 py-1 text-xs"
              onClick={() => setTopicIndex((index) => Math.max(0, index - 1))}
            >
              Prev
            </button>
            <button
              className="rounded border border-[#314052] px-2 py-1 text-xs"
              onClick={() => setTopicIndex((index) => Math.min(topicQuestions.length - 1, index + 1))}
            >
              Next
            </button>
            <span className="text-xs text-slate-400">
              {topicIndex + 1} / {topicQuestions.length}
            </span>
            <button className="rounded border border-[#314052] px-2 py-1 text-xs text-slate-300" onClick={resetProgress}>
              Reset progress
            </button>
          </>
        ) : null}
        <div className="flex w-full flex-wrap items-center gap-2 text-xs md:ml-auto md:w-auto">
          {screen === "exam" ? (
            <span className="rounded bg-[#1b2836] px-2 py-1 text-slate-300">
              {examStatus.filter((status) => status === "passing").length}/{examQuestions.length} passing
            </span>
          ) : (
            <span className="rounded bg-[#1b2836] px-2 py-1 text-slate-300">
              {completed.size} solved · {Object.values(progress).filter((status) => status === "mastered").length} mastered · {remaining} remaining
            </span>
          )}
          <span className={`rounded px-2 py-1 ${runtimeReady ? "bg-emerald-900/50 text-emerald-200" : "bg-[#1b2836] text-slate-400"}`}>
            {runtimeReady ? "Python Ready" : "Loading Python..."}
          </span>
          <button
            className={`rounded px-2 py-2 md:py-1 ${teachOpen ? "bg-amber-700/80" : "border border-[#314052]"}`}
            onClick={() => setTeachOpen((open) => !open)}
          >
            Teach mode
          </button>
          <button
            className="rounded bg-emerald-600 px-3 py-2 font-medium text-emerald-950 disabled:opacity-60 md:py-1"
            onClick={run}
            disabled={running}
          >
            {running && !runtimeReady ? (
              <span className="inline-flex items-center gap-1">
                <span className="inline-block h-3 w-3 animate-spin rounded-full border-2 border-emerald-950/30 border-t-emerald-950" />
                Loading Python...
              </span>
            ) : running ? (
              "Running…"
            ) : (
              "Run code"
            )}
          </button>
        </div>
      </header>

      <div className="flex flex-col md:min-h-0 md:flex-1 md:flex-row">
        <section className="flex w-full shrink-0 flex-col border-b border-[#273140] md:w-[22rem] md:border-b-0 md:border-r">
          <div className="border-b border-[#273140] px-3 py-2">
            <div className="text-[11px] uppercase tracking-wider text-amber-200/80">
              {archetype.lab} · type {question.archetype} · variation {question.variation}
            </div>
            <h1 className="text-base font-semibold">{question.title}</h1>
            <p className="mt-1 text-xs text-slate-400">{archetype.blurb}</p>
          </div>
          {screen === "practice" && (
          <div className="flex gap-1 overflow-x-auto border-b border-[#273140] px-2 py-1">
            {archetypes.map((item) => {
              const stats = archetypeProgress[item.id];
              const mark = archetypeMark(stats);
              return (
                <button
                  key={item.id}
                  title={`${item.name}: ${stats.solved}/${stats.total} solved, ${stats.mastered} mastered`}
                  className={`shrink-0 rounded px-1.5 py-0.5 text-[11px] ${
                    item.id === question.archetype ? "bg-amber-700/70 text-amber-50" : "bg-[#1b2430] text-slate-400"
                  }`}
                  onClick={() => {
                    setMode("topic");
                    setArchetypeId(item.id);
                    setTopicIndex(0);
                  }}
                >
                  {item.id}
                  {mark ? <span className="text-emerald-300"> {mark}</span> : null}
                </button>
              );
            })}
          </div>
          )}
          <pre className="overflow-auto whitespace-pre-wrap px-3 py-3 font-sans text-[13px] leading-6 text-slate-200 md:min-h-0 md:flex-1">
            {question.prompt}
          </pre>
        </section>

        <section className="flex min-w-0 flex-1 flex-col">
          <div className="flex items-center justify-between border-b border-[#273140] px-3 py-1 text-xs text-slate-400">
            <span>main.py · Ctrl+Enter runs</span>
            <button
              className="rounded border border-[#314052] px-2 py-0.5"
              onClick={() => setCode(STARTER)}
            >
              Reset code
            </button>
          </div>
          <div className="h-[50vh] min-h-[240px] min-w-0 md:h-auto md:min-h-[220px] md:flex-1">
            <CodeMirror
              value={code}
              height="100%"
              theme={oneDark}
              extensions={extensions}
              onChange={setCode}
              basicSetup={{ lineNumbers: true, foldGutter: false, indentOnInput: true, tabSize: 4 }}
            />
          </div>
          <div className="grid grid-cols-1 border-t border-[#273140] md:h-40 md:grid-cols-[1.2fr_1fr]">
            <label className="flex min-h-36 min-w-0 flex-col md:min-h-0">
              <span className="border-b border-[#273140] px-3 py-1 text-[11px] uppercase tracking-wider text-slate-400">
                Standard input
              </span>
              <textarea
                className="min-h-28 flex-1 resize-none bg-[#0e141c] px-3 py-2 font-mono text-base leading-5 outline-none md:min-h-0 md:text-[12.5px]"
                value={stdin}
                spellCheck={false}
                onChange={(event) => setStdin(event.target.value)}
              />
            </label>
            <div className="flex min-h-36 min-w-0 flex-col border-t border-[#273140] md:min-h-0 md:border-t-0 md:border-l">
              <div className="flex gap-1 overflow-x-auto border-b border-[#273140] px-2 py-1">
                {question.files.length === 0 && (
                  <span className="text-[11px] text-slate-500">No virtual file for this question</span>
                )}
                {question.files.map((file, index) => (
                  <button
                    key={file.name}
                    className={`rounded px-2 py-0.5 text-[11px] ${fileTab === index ? "bg-[#2a3848]" : "text-slate-400"}`}
                    onClick={() => setFileTab(index)}
                  >
                    {file.name}
                  </button>
                ))}
              </div>
              <pre className="min-h-0 flex-1 overflow-auto px-3 py-2 font-mono text-[12px] leading-5 text-slate-300">
                {question.files[fileTab]?.content || ""}
              </pre>
            </div>
          </div>
          <div className="border-t border-[#273140] bg-[#121820] px-3 py-2">
            <div className="flex flex-wrap items-center gap-2 text-xs md:flex-nowrap">
              <button className="rounded bg-amber-600 px-2 py-1 font-medium text-amber-950" onClick={revealHint}>
                Reveal next line hint
              </button>
              <button className="rounded border border-[#314052] px-2 py-1" onClick={hideHints}>
                Hide hints
              </button>
              <span className="text-slate-400">
                {hintCount} / {question.hintLines.length} lines
              </span>
            </div>
            {hintsOpen && revealed.length > 0 && (
              <div className="mt-2 overflow-hidden rounded border border-amber-900/50">
                <CodeMirror
                  value={revealed.join("\n")}
                  editable={false}
                  readOnly
                  theme={oneDark}
                  extensions={hintExtensions}
                  basicSetup={{
                    lineNumbers: true,
                    foldGutter: false,
                    highlightActiveLine: true,
                    highlightActiveLineGutter: false,
                    dropCursor: false,
                    allowMultipleSelections: false,
                    indentOnInput: false,
                    bracketMatching: false,
                    closeBrackets: false,
                    autocompletion: false,
                    rectangularSelection: false,
                    crosshairCursor: false,
                    highlightSelectionMatches: false,
                    searchKeymap: false,
                  }}
                  height={`${revealed.length * 22 + 10}px`}
                />
              </div>
            )}
          </div>
        </section>

        {teachOpen && (
          <aside className="fixed inset-0 z-30 overflow-auto bg-[#121820] px-3 py-3 text-sm md:static md:z-auto md:w-[22rem] md:shrink-0 md:border-l md:border-[#273140]">
            <div className="mb-3 flex items-center justify-between md:hidden">
              <h2 className="text-xs uppercase tracking-wider text-amber-200/80">Teach mode</h2>
              <button className="rounded border border-[#314052] px-3 py-2 text-xs" onClick={() => setTeachOpen(false)}>
                Close
              </button>
            </div>
            <h2 className="hidden text-xs uppercase tracking-wider text-amber-200/80 md:block">Teach mode</h2>
            <h3 className="mt-3 text-xs font-semibold uppercase tracking-wider text-slate-400">Concept breakdown</h3>
            <ul className="mt-1 flex flex-wrap gap-1">
              {question.concepts.map((concept) => (
                <li key={concept} className="rounded bg-[#243140] px-2 py-0.5 font-mono text-[12px] text-sky-100">
                  {concept}
                </li>
              ))}
            </ul>
            <h3 className="mt-4 text-xs font-semibold uppercase tracking-wider text-slate-400">Step-by-step logic</h3>
            <ol className="mt-1 list-decimal space-y-1 pl-4 text-[13px] leading-5 text-slate-200">
              {question.blueprint.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ol>
            <h3 className="mt-4 text-xs font-semibold uppercase tracking-wider text-slate-400">zyBooks gotchas</h3>
            <ul className="mt-1 space-y-1 text-[13px] leading-5 text-slate-200">
              {question.gotchas.map((item) => (
                <li key={item} className="rounded border border-rose-900/50 bg-rose-950/30 px-2 py-1">
                  {item}
                </li>
              ))}
            </ul>
            <h3 className="mt-4 text-xs font-semibold uppercase tracking-wider text-slate-400">Chapter 29 cousin</h3>
            <p className="mt-1 text-[13px] leading-5 text-slate-300">{question.cousin}</p>
            <h3 className="mt-4 text-xs font-semibold uppercase tracking-wider text-sky-200/90">OA help() Lookup Tip</h3>
            <div className="mt-1 rounded border border-sky-900/60 bg-sky-950/40 px-2 py-2">
              <p className="text-[13px] leading-5 text-slate-200">
                Type this in main.py and click Run to view official Python docs (delete before submitting):
              </p>
              <pre className="mt-2 overflow-auto font-mono text-[12px] leading-5 text-sky-100">{(question.helpTips || []).join("\n")}</pre>
            </div>
          </aside>
        )}
      </div>

      <section className="border-t border-[#273140] bg-[#0e141c] md:h-[34%] md:min-h-48 md:overflow-auto">
        <div className="sticky top-0 flex flex-wrap items-center gap-3 border-b border-[#273140] bg-[#121820] px-3 py-1.5 text-xs md:flex-nowrap">
          <span className="font-medium">Test suite and output diff</span>
          {testResults && (
            <>
              <span className={passedCount === testResults.length ? "text-emerald-300" : "text-amber-200"}>
                {passedCount}/{testResults.length} passed
              </span>
              <span className="text-slate-300">{overall}% character match</span>
            </>
          )}
          <span className="text-slate-500">· space · → tab · ↵ newline · rose is missing · amber is extra</span>
          {runError && <span className="text-rose-300">{runError}</span>}
        </div>
        <div className="grid gap-3 p-3 lg:grid-cols-[0.8fr_1.2fr]">
          <div>
            <h3 className="mb-1 text-[11px] uppercase tracking-wider text-slate-400">Console run (your stdin)</h3>
            {consoleResult?.error && (
              <pre className="mb-2 overflow-auto whitespace-pre-wrap rounded bg-rose-950/40 p-2 font-mono text-[12px] text-rose-100">
                {consoleResult.error}
              </pre>
            )}
            <div className="rounded border border-[#273140] p-2">
              <VisibleText text={consoleResult ? consoleResult.output : ""} />
            </div>
          </div>
          <div className="space-y-2">
            {(testResults || question.tests.map((test) => ({ ...test, pending: true }))).map((test) => (
              <article key={test.name} className="rounded border border-[#273140]">
                <header className="flex items-center gap-2 border-b border-[#273140] px-2 py-1 text-xs">
                  <span
                    className={`rounded px-1.5 py-0.5 font-medium ${
                      test.pending
                        ? "bg-slate-700 text-slate-200"
                        : test.passed
                          ? "bg-emerald-700 text-emerald-50"
                          : "bg-rose-700 text-rose-50"
                    }`}
                  >
                    {test.pending ? "Not run" : test.passed ? "Pass" : "Fail"}
                  </span>
                  <span>{test.name}</span>
                  {!test.visible && <span className="text-slate-500">Hidden case</span>}
                  {!test.pending && <span className="ml-auto text-slate-400">{test.percent}%</span>}
                </header>
                {test.pending && test.visible && (
                  <div className="grid gap-2 p-2 md:grid-cols-2">
                    <div>
                      <div className="mb-1 text-[11px] text-slate-500">Expected</div>
                      <VisibleText text={test.expected} />
                    </div>
                    <div>
                      <div className="mb-1 text-[11px] text-slate-500">Stdin for this case</div>
                      <VisibleText text={test.stdin} />
                    </div>
                  </div>
                )}
                {test.pending && !test.visible && (
                  <p className="px-2 py-2 text-xs text-slate-500">Expected output stays hidden until you run.</p>
                )}
                {!test.pending && (
                  <div className="space-y-2 p-2">
                    {test.error && (
                      <pre className="overflow-auto whitespace-pre-wrap rounded bg-rose-950/40 p-2 font-mono text-[12px] text-rose-100">
                        {test.error}
                      </pre>
                    )}
                    <div className="grid gap-2 md:grid-cols-2">
                      <div>
                        <div className="mb-1 text-[11px] text-slate-500">My output</div>
                        <VisibleText text={test.output} />
                      </div>
                      <div>
                        <div className="mb-1 text-[11px] text-slate-500">Expected</div>
                        <VisibleText text={test.expected} />
                      </div>
                    </div>
                    <div>
                      <div className="mb-1 text-[11px] text-slate-500">Character diff</div>
                      <InlineDiff expected={test.expected} actual={test.output} />
                    </div>
                  </div>
                )}
              </article>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
