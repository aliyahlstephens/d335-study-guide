import { readFileSync } from "node:fs";
import { loadPyodide } from "pyodide";

const bank = JSON.parse(readFileSync(new URL("../src/data/questions.json", import.meta.url)));
const ids = ["01-01", "02-01", "06-01", "08-01", "09-03", "11-01", "12-01", "13-01", "15-01", "15-05"];
const questions = bank.questions.filter((item) => ids.includes(item.id));

const pyodide = await loadPyodide();
await pyodide.runPythonAsync(`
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
`);

function splitStdin(text) {
  const parts = String(text || "").replace(/\r\n/g, "\n").split("\n");
  if (parts.length && parts[parts.length - 1] === "") parts.pop();
  return parts;
}

let failed = 0;
for (const question of questions) {
  for (const test of question.tests) {
    const files = {};
    for (const file of question.files) files[file.name] = file.content;
    Object.assign(files, test.files || {});
    const payload = JSON.stringify({
      code: question.solution,
      lines: splitStdin(test.stdin),
      files,
    });
    pyodide.globals.set("payload", payload);
    const encoded = pyodide.runPython("run_case_json(payload)");
    const result = JSON.parse(encoded);
    const ok = !result.error && result.output === test.expected;
    if (!ok) {
      failed += 1;
      console.log("FAIL", question.id, test.name);
      console.log("error", result.error);
      console.log("expected", JSON.stringify(test.expected));
      console.log("actual", JSON.stringify(result.output));
    }
  }
}
if (failed) {
  console.error(`${failed} runner checks failed`);
  process.exit(1);
}
console.log(`Runner matched ${questions.length} reference solutions`);
