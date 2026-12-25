import path from "path"
import { realpathSync } from "node:fs"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vitest/config"

// https://vite.dev/config/
export default defineConfig({
  // USAP2FX-001：真实路径根，避免 Windows subst／symlink 下 root 与模块 id 异盘，
  // 致 Vite build-html 将 path.relative 的绝对结果交给 Rollup fileName。
  root: realpathSync(__dirname),
  // FRONTEND-MERGE 批3：BrowserRouter 深链直开须绝对基路径（原 './' 致 /agents/:id 两级深链取不到产物白屏；
  // 站点挂域名根，绝对根基安全；旧版为 hash 路由故从未触发）
  base: '/',
  // SITE-SEC-001 B-5：关 kimi-plugin-inspect-react（code-path 注入插件，产物含 "code-path":"src\\components\\…"）
  // 依赖保留在 package.json（可再启用），生产构建不再注入
  plugins: [react()],
  server: {
    port: 3000,
  },
  // TEST-FILES-UNIFY-001 步2：测试配置（照旧树在册口径：jsdom 环境 + setup + globals + 关 css）
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    globals: true,
    css: false,
  },
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  // FRONTEND-PERF-001（L1SI207）：路由级分包配套——react 全家固化 vendor-react 长缓存；
  // 其余 node_modules 不强制归并（随动态 import 落页面块，防重依赖被拉回首屏）
  build: {
    rollupOptions: {
      output: {
        manualChunks(id: string) {
          if (!id.includes('node_modules')) return undefined
          if (/[\\/]node_modules[\\/](react|react-dom|scheduler|react-router|react-router-dom|@remix-run)[\\/]/.test(id))
            return 'vendor-react'
          return undefined
        },
      },
    },
  },
});
