let pyodidePromise = null;
let runnerReady = false;

const RUNNER = `
import sys, io, builtins, os, traceback, json

WORK = "/home/pyodide"
os.makedirs(WORK, exist_ok=True)
os.chdir(WORK)
if WORK not in sys.path:
    sys.path.insert(0, WORK)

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
    iterator = iter(lines)
    def _input(prompt=""):
        try:
            return next(iterator)
        except StopIteration:
            raise EOFError("EOF when reading a line")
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

async function getPyodide() {
  if (!pyodidePromise) {
    importScripts("/pyodide/pyodide.js");
    pyodidePromise = loadPyodide({ indexURL: "/pyodide/" });
  }
  return pyodidePromise;
}

self.onmessage = async (event) => {
  const { id, code, cases } = event.data;
  try {
    const pyodide = await getPyodide();
    if (!runnerReady) {
      await pyodide.runPythonAsync(RUNNER);
      runnerReady = true;
    }
    const results = [];
    for (const test of cases) {
      const payload = JSON.stringify({
        code,
        lines: splitStdin(test.stdin),
        files: test.files || {},
      });
      pyodide.globals.set("payload", payload);
      const encoded = pyodide.runPython("run_case_json(payload)");
      results.push({
        name: test.name,
        ...JSON.parse(encoded),
      });
    }
    self.postMessage({ id, ok: true, results });
  } catch (error) {
    self.postMessage({
      id,
      ok: false,
      error: error && error.stack ? String(error.stack) : String(error),
    });
  }
};
