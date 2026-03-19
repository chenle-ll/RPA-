import { defineConfig, loadEnv } from "vite";
import vue from "@vitejs/plugin-vue";
import { resolve } from "path";
//引入自动引入插件
import AutoImport from "unplugin-auto-import/vite";
import Components from "unplugin-vue-components/vite";
import { ElementPlusResolver } from "unplugin-vue-components/resolvers";

// https://vitejs.dev/config/
export default defineConfig(({ mode }: ConfigEnv) => {
  const env = loadEnv(mode, process.cwd(), "");

  const baseConfig = {
    // 开发或生产环境服务的公共基础路径
    base: "",

    // 插件配置
    plugins: [
      vue(),
      AutoImport({
        imports: ["vue"],
        dts: "src/auto-import.d.ts",
        eslintrc: {
          enabled: true,
        },
        resolvers: [ElementPlusResolver()],
      }),
      Components({
        dirs: ["src/components", "src/otherComponents"],
      }),
      {
        name: "html-transform",
        transformIndexHtml(html) {
          // 将环境变量注入到 HTML 中
          return html.replace(/<%= VITE_TDT_TOKEN %>/g, env.VITE_TDT_TOKEN);
        },
      },
    ],

    resolve: {
      // 配置别名
      alias: {
        "@": resolve(__dirname, "src"),
      },

      // 导入时想要省略的扩展名列表
      extensions: [".js", ".ts", ".json"],
    },

    // 配置 scss 预处理器
    // css: {
    //   preprocessorOptions: {
    //     scss: {
    //       additionalData:
    //         '@import "src/assets/styles/mixin.scss"; @import "src/assets/styles/index.scss";',
    //     },
    //   },
    // },
    // 配置运行环境
    define: {
      __APP_ENV__: env.APP_ENV,
    },

    // 服务
    server: {
      port: "5173",
      host: true,
      open: true,
      // 代理
      proxy: {
        "/api": {
          // target: "http://192.168.240.27:5000", //测试
          target: "http://localhost:5000", //测试
          changeOrigin: true,
          // rewrite: (path) => path.replace(/^\/api/, "/server"), //正式
          // rewrite: (path) => path.replace(/^\/api/, ""), //测试
          secure: false, //不校验安全性 代理到https得时候需要打开
        },
      },
    },
    // esbuild: {
    //   drop: mode === "production" ? ["console", "debugger"] : [],
    // },
  };
  // // 环境特定配置
  if (mode === "test") {
    return {
      ...baseConfig,
      build: {
        outDir: "dist-test",
        sourcemap: true,
      },
    };
  } else {
    // 默认开发环境配置
    return {
      ...baseConfig,
    };
  }

  // if (mode === "test") {
  //   config["build"] = {
  //     outDir: "dist-test",
  //     sourcemap: true,
  //   };
  // }
  // return config;
});
