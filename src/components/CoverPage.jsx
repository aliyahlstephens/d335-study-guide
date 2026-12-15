export default function CoverPage({
  onStartExam,
  onPracticeTopic,
  pythonReady,
  solvedCount,
  totalCount,
  masteredArchetypes,
  archetypeCount,
  timerEnabled,
  onToggleTimer,
}) {
  const solvedPercent = totalCount ? Math.round((solvedCount / totalCount) * 100) : 0;
  return (
    <div className="h-full overflow-auto bg-[#0c1016] text-[#e7edf5]">
      <div className="mx-auto flex min-h-full max-w-3xl flex-col justify-center px-4 py-10 md:px-6 md:py-16">
        <div className="flex flex-col items-start gap-2 md:flex-row md:items-center md:justify-between md:gap-3">
          <p className="text-xs font-medium uppercase tracking-[0.22em] text-amber-200/80">
            Western Governors University · D335
          </p>
          <span className={`rounded px-2 py-1 text-[11px] ${pythonReady ? "bg-emerald-900/50 text-emerald-200" : "bg-[#1b2836] text-slate-400"}`}>
            {pythonReady ? "Python Ready" : "Loading Python..."}
          </span>
        </div>
        <h1 className="mt-3 text-3xl font-semibold tracking-tight text-white md:text-4xl">
          Objective Assessment Practice Simulator
        </h1>
        <p className="mt-4 max-w-2xl text-base leading-7 text-slate-300">
          A full-length practice sitting for Introduction to Programming in Python. Each attempt is
          15 live coding questions. Your program runs in the browser on Python 3, and a question
          passes only when every test case matches the expected output exactly, including spaces,
          capitalization, and newlines.
        </p>

        <dl className="mt-8 grid grid-cols-1 gap-3 md:grid-cols-3">
          <div className="rounded-lg border border-[#314052] bg-[#121820] px-4 py-3">
            <dt className="text-[11px] uppercase tracking-wider text-slate-500">Questions</dt>
            <dd className="mt-1 text-sm text-slate-200">15 coding tasks, one of each exam pattern</dd>
          </div>
          <div className="rounded-lg border border-[#314052] bg-[#121820] px-4 py-3">
            <dt className="text-[11px] uppercase tracking-wider text-slate-500">Grading</dt>
            <dd className="mt-1 text-sm text-slate-200">Exact output match, the same way zyBooks scores</dd>
          </div>
          <div className="rounded-lg border border-[#314052] bg-[#121820] px-4 py-3">
            <dt className="text-[11px] uppercase tracking-wider text-slate-500">Runtime</dt>
            <dd className="mt-1 text-sm text-slate-200">Python 3 in the browser, including files and input</dd>
          </div>
        </dl>

        <section className="mt-8 rounded-lg border border-[#314052] bg-[#121820] px-4 py-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm font-medium text-slate-100">
              {solvedCount} / {totalCount} Variations Solved
            </p>
            <p className="rounded bg-emerald-900/40 px-2 py-1 text-xs text-emerald-200">
              {masteredArchetypes} / {archetypeCount} Archetypes Mastered
            </p>
          </div>
          <div className="mt-3 h-2 overflow-hidden rounded-full bg-[#1b2836]" role="progressbar" aria-valuenow={solvedCount} aria-valuemin={0} aria-valuemax={totalCount} aria-label="Variations solved">
            <div className="h-full rounded-full bg-emerald-500" style={{ width: `${solvedPercent}%` }} />
          </div>
          <p className="mt-2 text-xs text-slate-500">
            Saved in this browser. A variation is solved when every test passes. An archetype is mastered when all 10 variations are solved without hints.
          </p>
        </section>

        <div className="mt-8 flex flex-wrap items-center gap-3">
          <button
            className="w-full rounded-md bg-emerald-500 px-5 py-3 text-sm font-semibold text-emerald-950 md:w-auto md:py-2.5"
            onClick={onStartExam}
          >
            Take Practice Test
          </button>
          <button
            type="button"
            role="switch"
            aria-checked={timerEnabled}
            className="inline-flex w-full items-center gap-2 rounded-md border border-[#314052] px-3 py-3 text-sm text-slate-200 md:w-auto md:py-2"
            onClick={() => onToggleTimer(!timerEnabled)}
          >
            <span className={`relative h-5 w-9 rounded-full ${timerEnabled ? "bg-emerald-500" : "bg-[#2a3848]"}`}>
              <span className={`absolute top-0.5 h-4 w-4 rounded-full bg-white transition-transform ${timerEnabled ? "translate-x-4" : "translate-x-0.5"}`} />
            </span>
            Simulate Real OA Timer (120 mins)
          </button>
          <button
            className="w-full rounded-md border border-[#314052] px-5 py-3 text-sm text-slate-200 md:w-auto md:py-2.5"
            onClick={onPracticeTopic}
          >
            Practice by Topic
          </button>
        </div>

        <details className="group mt-10 rounded-lg border border-[#314052] bg-[#121820]">
          <summary className="cursor-pointer list-none px-4 py-3 text-sm font-medium text-slate-100">
            <span className="mr-2 text-amber-200/80 group-open:hidden">▸</span>
            <span className="mr-2 hidden text-amber-200/80 group-open:inline">▾</span>
            About this test and how to use this study guide
          </summary>
          <div className="space-y-5 border-t border-[#273140] px-4 py-4 text-sm leading-6 text-slate-300">
            <section>
              <h2 className="font-medium text-slate-100">10 variations per question type</h2>
              <p className="mt-1">
                The objective assessment is built from 15 core problem archetypes. This guide holds
                10 unique variations of each archetype, 150 questions in total. Take Practice Test
                draws 1 variation at random from each of the 15 categories, in order: question 1 is
                a variation of archetype 1, question 2 is a variation of archetype 2, and so on
                through question 15. Every new attempt keeps that exam structure and swaps in fresh
                numbers, names, and scenarios.
              </p>
            </section>
            <section>
              <h2 className="font-medium text-slate-100">How to use the study tools</h2>
              <ul className="mt-2 space-y-2">
                <li>
                  <span className="text-amber-100">Line-by-line hints.</span> When you are stuck,
                  Reveal next line hint shows one additional line of the reference solution, with a
                  short comment on what that line does. Hide hints clears the list so you can try
                  the rest yourself.
                </li>
                <li>
                  <span className="text-amber-100">Teach mode.</span> The header button opens a
                  side panel for the active question: the concepts it uses, a plain-English
                  blueprint of why each step exists, and the formatting traps that usually fail
                  the autograder.
                </li>
                <li>
                  <span className="text-amber-100">Output diff checker.</span> Run code compares
                  your output with the expected output. Spaces show as ·, tabs as →, and newlines
                  as ↵, so a missing space or a capitalization mismatch is visible the way it is in
                  zyBooks.
                </li>
              </ul>
            </section>
            <section>
              <h2 className="font-medium text-slate-100">Built-in help(...) documentation (allowed on the real OA)</h2>
              <p className="mt-1">
                On the actual WGU D335 exam you are not required to memorize every method or file
                mode. Instead of opening a hint, type help(object) at the top of main.py and click
                Run code. The official Python documentation prints in the console.
              </p>
              <ul className="mt-2 list-disc space-y-1 pl-5">
                <li><span className="font-mono text-sky-100">help(open)</span> — check file modes ('r', 'w', 'a')</li>
                <li><span className="font-mono text-sky-100">help(str.split)</span> or <span className="font-mono text-sky-100">help(dict.get)</span> — check a specific method</li>
                <li><span className="font-mono text-sky-100">help(str)</span>, <span className="font-mono text-sky-100">help(list)</span>, or <span className="font-mono text-sky-100">help(dict)</span> — browse all methods for a data type</li>
                <li><span className="font-mono text-sky-100">import csv</span> then <span className="font-mono text-sky-100">help(csv.reader)</span>, or <span className="font-mono text-sky-100">import &lt;module&gt;; help(&lt;module&gt;)</span> — inspect modules and functions</li>
              </ul>
              <p className="mt-2">
                Delete or comment out the help(...) line once you have the syntax you need. If you
                leave it in, that documentation is part of your output and the diff check will fail.
              </p>
            </section>
          </div>
        </details>
      </div>
    </div>
  );
}
