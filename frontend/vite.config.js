import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

// En desarrollo, las llamadas a la API se redirigen al backend de FastAPI (puerto 8000).
// En producción, FastAPI sirve la carpeta compilada (app/static).
export default defineConfig({
  plugins: [vue()],
  build: { outDir: "../app/static", emptyOutDir: true },
  server: {
    proxy: {
      "/api": "http://localhost:8000",
      "/figuras": "http://localhost:8000",
      "/ws": { target: "ws://localhost:8000", ws: true },
    },
  },
});
