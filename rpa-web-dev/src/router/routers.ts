import { RouteRecordRaw } from "vue-router";
import Layout from "@/components/Layout/index.vue";

export const commonRoutes: Array<RouteRecordRaw> = [
  {
    path: "/",
    component: Layout,
    meta: {
      title: "首页",
    },
    redirect: "/home",
    children: [
      {
        path: "/home",
        // component: componentMap['home']
        meta: {
          title: "首页",
        },
        component: () => import("@/view/home/index.vue"),
      },
    ],
  },
  {
    path: "/shudu",
    component: Layout,
    meta: {
      title: "首页",
    },
    children: [
      {
        path: "/shudu",
        // component: componentMap['home']
        meta: {
          title: "首页",
        },
        component: () => import("@/view/shudu/index.vue"),
      },
    ],
  },
  {
    path: "/shudu1",
    component: Layout,
    meta: {
      title: "首页",
    },
    children: [
      {
        path: "/shudu1",
        // component: componentMap['home']
        meta: {
          title: "首页",
        },
        component: () => import("@/view/shudu/index1.vue"),
      },
    ],
  },
  {
    path: "/map",
    component: Layout,
    meta: {
      title: "地图",
    },
    children: [
      {
        path: "/map",
        // component: componentMap['home']
        meta: {
          title: "地图",
        },
        component: () => import("@/view/map/index2.vue"),
      },
    ],
  },
];
