// The Vite dev server doubles as a tiny backend-for-frontend (BFF).
// The browser only ever calls its own origin at /agent/*. This proxy forwards those calls to the
// Agent Server and adds the API key on the server side, so the key never reaches the browser.
// In production your own backend does the same job (and checks who the user is first).
import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  // "" as the prefix loads every variable from .env, but only into this Node process.
  const env = loadEnv(mode, process.cwd(), "");
  const target = env.AGENT_SERVER_URL || "http://127.0.0.1:2024";
  const apiKey = env.LANGGRAPH_API_KEY;

  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: {
        "/agent": {
          target,
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/agent/, ""),
          configure: (proxy) => {
            proxy.on("proxyReq", (req) => {
              if (apiKey) req.setHeader("x-api-key", apiKey);
            });
          },
        },
      },
    },
  };
});
