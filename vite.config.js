import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import fs from "node:fs";
import path from "node:path";

const pyodideDir = path.resolve("node_modules/pyodide");

const types = {
  ".wasm": "application/wasm",
  ".js": "text/javascript",
  ".mjs": "text/javascript",
  ".json": "application/json",
  ".data": "application/octet-stream",
  ".zip": "application/zip",
  ".whl": "application/octet-stream",
};

function servePyodide() {
  const handler = (req, res, next) => {
    const raw = decodeURIComponent((req.url || "/").split("?")[0]);
    const file = path.normalize(path.join(pyodideDir, raw));
    if (!file.startsWith(pyodideDir)) return next();
    if (!fs.existsSync(file) || fs.statSync(file).isDirectory()) return next();
    const type = types[path.extname(file)];
    if (type) res.setHeader("Content-Type", type);
    res.setHeader("Content-Length", fs.statSync(file).size);
    fs.createReadStream(file).pipe(res);
  };

  return {
    name: "serve-pyodide",
    configureServer(server) {
      server.middlewares.use("/pyodide", handler);
    },
    configurePreviewServer(server) {
      server.middlewares.use("/pyodide", handler);
    },
    closeBundle() {
      const dest = path.resolve("dist/pyodide");
      if (fs.existsSync(pyodideDir)) {
        fs.cpSync(pyodideDir, dest, { recursive: true });
      }
    },
  };
}

export default defineConfig({
  base: "./",
  plugins: [react(), tailwindcss(), servePyodide()],
  server: {
    host: "0.0.0.0",
    port: 5173,
  },
});
