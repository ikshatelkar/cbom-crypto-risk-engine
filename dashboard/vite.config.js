import { defineConfig } from "vite";

// Polling helps Docker Desktop on Windows pick up bind-mounted file changes.
export default defineConfig({
  server: {
    host: true,
    port: 5173,
    watch: {
      usePolling: true,
      interval: 200,
    },
  },
});
