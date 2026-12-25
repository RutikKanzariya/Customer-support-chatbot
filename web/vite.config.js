import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development, forward API calls to the Python server on port 8000.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/ask": "http://127.0.0.1:8000", "/mode": "http://127.0.0.1:8000" } },
});
