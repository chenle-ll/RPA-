import request from "@/utils/request";
import { IResultType } from "./interface";

// 企业信息
export const getToDoList = (params?: any) => {
  return request<IResultType>({
    url: "/api/getToDoList",
    method: "get",
    params,
  });
};

// 登录
export const loginOAGLD = (params?: any) => {
  return request<IResultType>({
    url: "/api/login",
    method: "post",
    data: params,
  });
};
// 下载
export const downloadZip = (params?: any) => {
  return request<IResultType>({
    url: "/api/downloadFile",
    method: "post",
    data: params,
  });
};
// 登录
export const loginSystem = (params?: any) => {
  return request<IResultType>({
    url: "/api/login-system",
    method: "POST",
    data: params,
  });
};
// 获取配置文件数据
export const getConfigData = (params?: any) => {
  return request<IResultType>({
    url: "/api/get-data",
    method: "get",
    params,
  });
};
// 执行手签章
export const printHandSignature = (params?: any) => {
  return request<IResultType>({
    url: "/api/hand-signature",
    method: "post",
    data: params
  });
};
// 已办列表
export const getCompleteList = (params?: any) => {
  return request<IResultType>({
    url: "/api/get-completed/list",
    method: "get",
    params,
  });
};
// 退出进程
export const exitProcess = () => {
  return request<IResultType>({
    url: "/api/exit-process",
    method: "get",
  });
};
// 编辑OA模板
export const saveTemplate = () => {
  return request<IResultType>({
    url: "/api/edit/oa-template",
    method: "get",
  });
};