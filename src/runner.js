const EXECUTION_TIMEOUT_MS = 5000;

let worker = null;
let pythonReady = false;
let requestId = 0;
let readyPromise = null;
const readyListeners = new Set();

function workerUrl() {
  return new URL(`${import.meta.env.BASE_URL}pyodide-worker.js`, window.location.href);
}

function notifyReady(ready) {
  pythonReady = ready;
  readyListeners.forEach((listener) => listener(ready));
}

function ensureWorker() {
  if (!worker) {
    worker = new Worker(workerUrl());
    worker.addEventListener("error", () => {
      worker = null;
      readyPromise = null;
      notifyReady(false);
    });
  }
  return worker;
}

export function pythonIsReady() {
  return pythonReady;
}

export function onPythonReady(listener) {
  readyListeners.add(listener);
  listener(pythonReady);
  return () => readyListeners.delete(listener);
}

export function preloadPython() {
  if (pythonReady) return Promise.resolve();
  if (readyPromise) return readyPromise;

  readyPromise = new Promise((resolve, reject) => {
    const current = ensureWorker();
    const id = ++requestId;

    function onMessage(event) {
      const data = event.data;
      if (!data || data.type !== "ready" || data.id !== id) return;
      current.removeEventListener("message", onMessage);
      if (!data.ok) {
        readyPromise = null;
        notifyReady(false);
        reject(new Error(data.error || "Python failed to start."));
        return;
      }
      notifyReady(true);
      resolve();
    }

    current.addEventListener("message", onMessage);
    current.postMessage({ type: "init", id });
  });

  return readyPromise;
}

function resetWorker() {
  if (worker) worker.terminate();
  worker = null;
  readyPromise = null;
  notifyReady(false);
  preloadPython().catch(() => {});
}

export function runPythonCases(code, cases) {
  return preloadPython().then(
    () =>
      new Promise((resolve, reject) => {
        const current = ensureWorker();
        const id = ++requestId;
        let timer = null;

        function cleanup() {
          if (timer) clearTimeout(timer);
          current.removeEventListener("message", onMessage);
        }

        function onMessage(event) {
          const data = event.data;
          if (!data || data.id !== id) return;
          if (data.type === "exec-start") {
            if (timer) clearTimeout(timer);
            timer = setTimeout(() => {
              cleanup();
              resetWorker();
              reject(new Error("The run timed out. Python was reset. Check for an infinite loop."));
            }, EXECUTION_TIMEOUT_MS);
            return;
          }
          if (data.type !== "result") return;
          cleanup();
          if (!data.ok) {
            reject(new Error(data.error || "Python failed to run."));
            return;
          }
          resolve(data.results);
        }

        current.addEventListener("message", onMessage);
        current.postMessage({ type: "run", id, code, cases });
      }),
  );
}
