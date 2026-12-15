let pyodidePromise = null;
let runnerReady = false;

const RUNNER = `
import sys, io, builtins, os, traceback, json, pydoc

WORK = "/home/pyodide"
os.makedirs(WORK, exist_ok=True)
os.chdir(WORK)
if WORK not in sys.path:
    sys.path.insert(0, WORK)

pydoc.pager = pydoc.plainpager

def _sandbox_help(*args):
    if len(args) != 1:
        print("Tip: Pass a function, type, or module inside help() — for example: help(open), help(str.split), or import csv; help(csv).")
        return
    pydoc.help(args[0])

builtins.help = _sandbox_help

def run_case(code, lines, file_map):
    os.chdir(WORK)
    for name, content in file_map.items():
        parent = os.path.dirname(name)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(name, "w", newline="\\n") as handle:
            handle.write(content)
        if name.endswith(".py"):
            mod = os.path.splitext(os.path.basename(name))[0]
            sys.modules.pop(mod, None)
    pending = list(lines)
    def _input(prompt=""):
        if not pending:
            raise EOFError("EOF when reading a line")
        return pending.pop(0)
    buffer = io.StringIO()
    old_in, old_out, old_err = builtins.input, sys.stdout, sys.stderr
    builtins.input = _input
    sys.stdout = buffer
    sys.stderr = buffer
    namespace = {"__name__": "__main__"}
    try:
        exec(compile(code, "main.py", "exec"), namespace)
        return {"output": buffer.getvalue(), "error": None}
    except Exception:
        return {"output": buffer.getvalue(), "error": traceback.format_exc()}
    finally:
        builtins.input = old_in
        sys.stdout = old_out
        sys.stderr = old_err

def run_case_json(payload_text):
    payload = json.loads(payload_text)
    return json.dumps(run_case(payload["code"], payload["lines"], payload["files"]))
`;

function splitStdin(text) {
  const parts = String(text || "").replace(/\r\n/g, "\n").split("\n");
  if (parts.length && parts[parts.length - 1] === "") parts.pop();
  return parts;
}

function pyodideRoot() {
  return new URL("pyodide/", self.location.href).href;
}

async function getPyodide() {
  if (!pyodidePromise) {
    const root = pyodideRoot();
    importScripts(new URL("pyodide.js", root).href);
    pyodidePromise = loadPyodide({
      indexURL: root,
      stdin: () => {
        throw new Error("EOF when reading a line");
      },
    });
  }
  return pyodidePromise;
}

async function ensureRunner(pyodide) {
  if (!runnerReady) {
    await pyodide.runPythonAsync(RUNNER);
    runnerReady = true;
  }
}

self.onmessage = async (event) => {
  const message = event.data || {};
  const { type, id, code, cases } = message;
  if (type === "init") {
    try {
      const pyodide = await getPyodide();
      await ensureRunner(pyodide);
      self.postMessage({ type: "ready", id, ok: true });
    } catch (error) {
      pyodidePromise = null;
      runnerReady = false;
      self.postMessage({
        type: "ready",
        id,
        ok: false,
        error: error && error.stack ? String(error.stack) : String(error),
      });
    }
    return;
  }

  if (type !== "run") return;

  try {
    const pyodide = await getPyodide();
    await ensureRunner(pyodide);
    const results = [];
    for (const test of cases) {
      const payload = JSON.stringify({
        code,
        lines: splitStdin(test.stdin),
        files: test.files || {},
      });
      pyodide.globals.set("payload", payload);
      self.postMessage({ type: "exec-start", id });
      await new Promise((resolve) => setTimeout(resolve, 0));
      const encoded = await pyodide.runPythonAsync("run_case_json(payload)");
      results.push({
        name: test.name,
        ...JSON.parse(encoded),
      });
    }
    self.postMessage({ type: "result", id, ok: true, results });
  } catch (error) {
    self.postMessage({
      type: "result",
      id,
      ok: false,
      error: error && error.stack ? String(error.stack) : String(error),
    });
  }
};
