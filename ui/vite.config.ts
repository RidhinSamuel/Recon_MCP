import path from "node:path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": path.resolve(import.meta.dirname, "./src") } },
  server: { proxy: { "/api": "http://127.0.0.1:8790" } },
  // The built UI ships inside the Python package, so `recon ui` serves it after any install.
  build: { outDir: "../backend/recon/ui", emptyOutDir: true },
});
