import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// GitHub Pages serves the site from /<repo-name>/.
export default defineConfig({
  base: "/world-happiness-analysis/",
  plugins: [react()],
  build: {
    // plotly.js is one large pre-bundled module; split it out and silence the size warning.
    chunkSizeWarningLimit: 5000,
    rollupOptions: {
      output: { manualChunks: (id) => (id.includes("plotly") ? "plotly" : undefined) },
    },
  },
});
