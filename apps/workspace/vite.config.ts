import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import { quasar, transformAssetUrls } from "@quasar/vite-plugin";
import { fileURLToPath, URL } from "node:url";

// /api is proxied to the gateway in development; in Docker, nginx does the same.
export default defineConfig({
  plugins: [vue({ template: { transformAssetUrls } }), quasar({ sassVariables: fileURLToPath(new URL("./src/quasar-variables.sass", import.meta.url)) })],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: { port: 9000, proxy: { "/api": process.env.GATEWAY_URL ?? "http://localhost:8080" } },
});
