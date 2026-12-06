/**
 * Vite = the development server and build tool for the front-end.
 *
 * THE PROXY: the browser only ever talks to Vite (port 5173). Requests to
 * /api/... are forwarded by Vite to the FastAPI backend, with "/api" removed:
 *   browser -> http://localhost:5173/api/auth/login -> Vite -> http://api:8000/auth/login
 * Because the browser sees only ONE origin (localhost:5173), there are no CORS
 * problems during development. (For the deployed version we'll handle this in
 * Milestone 7.)
 */
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    host: true, // listen on all interfaces, so it's reachable from outside the container
    port: 5173,
    // Docker on Mac doesn't always pass file-change events into the container.
    // Polling checks files regularly, so the page reloads when you edit code.
    watch: { usePolling: true },
    proxy: {
      "/api": {
        // Inside Docker Compose the backend is reachable as "api" (set in docker-compose.yml)
        target: process.env.API_URL ?? "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
