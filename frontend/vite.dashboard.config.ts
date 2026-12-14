import { defineConfig } from "vite";
import { compression } from "vite-plugin-compression2";

export default defineConfig({
  build: {
    outDir: "../custom_components/issue_reporter/static/dashboard",
    emptyOutDir: true,
    target: "es2021",
    lib: {
      entry: "dashboard/src/index.ts",
      formats: ["es"],
      fileName: () => "issue-reporter.js"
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
