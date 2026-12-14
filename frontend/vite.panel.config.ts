import { defineConfig } from "vite";
import { compression } from "vite-plugin-compression2";

export default defineConfig({
  base: "./",
  build: {
    outDir: "../custom_components/issue_reporter/static/panel",
    emptyOutDir: true,
    target: "es2021",
    lib: {
      entry: "panel/src/index.ts",
      formats: ["es"],
      fileName: () => "issue-reporter-panel.js"
    },
    rollupOptions: {
      output: { chunkFileNames: "chunks/[name]-[hash].js" }
    }
  },
  plugins: [
    compression({ algorithms: ["gzip"], exclude: [/\.(br|gz)$/] }),
    compression({ algorithms: ["brotliCompress"], exclude: [/\.(br|gz)$/] })
  ]
});
