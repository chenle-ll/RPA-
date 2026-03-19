// 二次封装axios
import axios from "axios";
import { ElMessage } from "element-plus";
// import { useUserStore } from "@/store/login";
import router from "@/router/index";
import { getToken, setToken } from "@/utils/cookies";

let autoMessage: any = false;
// let loadingCount:number = 0;

// 创建一个实例
const instance = axios.create({
  // baseURL:
  //   import.meta.env.VITE_NODE_ENV === "production" ||
  //   import.meta.env.VITE_NODE_ENV === "test"
  //     ? ""
  //     : "/api",
  // baseURL: "",
  timeout: 1000 * 1000,
});

// 请求拦截器
instance.interceptors.request.use(
  (config) => {
    // if (config.url?.indexOf("administrative") != -1) {
    //   config.baseURL = "tdt";
    // }
    // autoMessage = config.autoMessage;
    // const userInfo = useUserStore();
    // if (userInfo && userInfo.userInfo.token) {
    //   config.headers["token"] = userInfo.userInfo.token;
    // }
    // if (config.url == "/gzmzj/api/user/phone/login" && getToken("gzzjToken")) {
    //   config.headers["gzzjToken"] = getToken("gzzjToken");
    // }
    // 正式服需要添加/server
    // if (import.meta.env.VITE_NODE_ENV === "production") {
    //   config.url = import.meta.env.VITE_PREFIX_URL + config.url;
    // }
    return config;
  },
  (err) => {
    return Promise.reject(err);
  }
);

// 响应拦截器
instance.interceptors.response.use(
  (result) => {
    const { code, message, status } = result.data;
    if (autoMessage) {
      if (code === 200) {
        // ElMessage.success(message)
      } else {
        ElMessage.error(message);
        return result;
      }
    }
    if (code === 200 || status === 200) {
      return result.data;
    } else if (code === 15000) {
      // 15000:登录过期
      // router.push("/login");
      //   const userInfo = useUserStore();
      // token过期需要退出省统一
      //   userInfo.logout(true);
      return result.data;
    } else if (
      result.data instanceof Blob ||
      result.headers["content-disposition"]
    ) {
      return result;
    } else {
      ElMessage.error(message);
      return result.data;
    }
  },
  (err) => {
    ElMessage.error(err);
    return Promise.reject(err);
  }
);

export default instance;
