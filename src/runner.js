let worker = null;
let pythonReady = false;
let requestId = 0;

function ensureWorker() {
  if (!worker) worker = new Worker("/pyodide-worker.js");
  return worker;
}

export function pythonIsReady() {
  return pythonReady;
}

export function runPythonCases(code, cases) {
  const current = ensureWorker();
  const id = ++requestId;
  const limit = pythonReady ? 12000 : 90000;

  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      current.removeEventListener("message", onMessage);
      current.terminate();
      worker = null;
      pythonReady = false;
      reject(new Error("The run timed out. Python was reset. Check for an infinite loop."));
    }, limit);

    function onMessage(event) {
      if (!event.data || event.data.id !== id) return;
      clearTimeout(timer);
      current.removeEventListener("message", onMessage);
      if (!event.data.ok) {
        reject(new Error(event.data.error || "Python failed to start."));
        return;
      }
      pythonReady = true;
      resolve(event.data.results);
    }

    current.addEventListener("message", onMessage);
    current.postMessage({ id, code, cases });
  });
}
