import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { TanStackRouterVite } from "@tanstack/router-plugin/vite";
import tsconfigPaths from "vite-tsconfig-paths";

export default defineConfig({
  plugins: [
    TanStackRouterVite({ target: "react", autoCodeSplitting: true }),
    react(),
    tailwindcss(),
    tsconfigPaths(),
  ],
  server: {
    // Docker Desktop on Windows doesn't propagate native fs change events
    // into the container across a bind mount, so chokidar needs polling to
    // see host-side edits at all.
    watch: {
      usePolling: true,
      interval: 300,
    },
  },
});
