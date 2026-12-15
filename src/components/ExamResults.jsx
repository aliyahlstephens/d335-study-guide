export default function ExamResults({ questions, statuses, archetypes, onRetake, onCover, onReview, timeUp }) {
  const passed = statuses.filter((status) => status === "passing").length;
  const total = questions.length;

  return (
    <div className="h-full overflow-auto bg-[#0c1016] text-[#e7edf5]">
      <div className="mx-auto max-w-3xl px-4 py-8 md:px-6 md:py-12">
        {timeUp && (
          <p className="mb-4 rounded-md border border-rose-800/70 bg-rose-950/50 px-3 py-2 text-sm font-medium text-rose-100">
            Time's Up — the 120-minute clock reached 00:00:00 and this attempt was submitted.
          </p>
        )}
        <p className="text-xs font-medium uppercase tracking-[0.22em] text-amber-200/80">Practice test results</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight md:text-4xl">
          {passed}/{total} passed
        </h1>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-300">
          A question counts as passed when every test case matches exactly. Open any row to return
          to that problem with your code, hints, and Teach mode still available.
        </p>

        <div className="mt-6 flex flex-wrap gap-3">
          <button
            className="w-full rounded-md bg-emerald-500 px-4 py-3 text-sm font-semibold text-emerald-950 md:w-auto md:py-2"
            onClick={onRetake}
          >
            Take another practice test
          </button>
          <button className="w-full rounded-md border border-[#314052] px-4 py-3 text-sm md:w-auto md:py-2" onClick={onCover}>
            Back to cover page
          </button>
        </div>

        <ol className="mt-8 divide-y divide-[#273140] overflow-hidden rounded-lg border border-[#314052]">
          {questions.map((question, index) => {
            const archetype = archetypes.find((item) => item.id === question.archetype);
            const status = statuses[index] || "unanswered";
            const passedRow = status === "passing";
            return (
              <li key={`${question.id}-${index}`} className="flex flex-col items-stretch gap-3 bg-[#121820] px-4 py-3 md:flex-row md:items-center">
                <span
                  className={`w-16 shrink-0 rounded px-2 py-1 text-center text-xs font-medium ${
                    passedRow ? "bg-emerald-800 text-emerald-50" : "bg-rose-900/70 text-rose-100"
                  }`}
                >
                  {passedRow ? "Passed" : "Review"}
                </span>
                <div className="min-w-0 flex-1">
                  <div className="text-sm font-medium">
                    Q{index + 1} · {archetype?.name}
                  </div>
                  <div className="truncate text-xs text-slate-400">
                    {archetype?.lab} · variation {question.variation} · {question.title}
                    {status === "unanswered" ? " · not run" : ""}
                    {status === "attempted" ? " · ran, tests still failing" : ""}
                  </div>
                </div>
                <button
                  className="shrink-0 rounded border border-[#314052] px-3 py-2 text-xs md:px-2 md:py-1"
                  onClick={() => onReview(index)}
                >
                  Open
                </button>
              </li>
            );
          })}
        </ol>
      </div>
    </div>
  );
}
