import { createRouter, createWebHashHistory, RouteRecordRaw } from "vue-router";
import { commonRoutes } from "./routers";

const routes: Array<RouteRecordRaw> = commonRoutes;

const router = createRouter({
  history: createWebHashHistory(), // 使用hash模式
  routes,
});

export default router;
