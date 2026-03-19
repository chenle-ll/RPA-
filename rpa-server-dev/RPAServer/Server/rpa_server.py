import os
import sys
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from threading import Thread
from tkinter import ttk
from typing import Any, Optional

import psutil
from flask import Flask, jsonify, request, send_from_directory
from RPAServer.RPA.common import get_path
from RPAServer.RPA.gld_project import download_zip, get_completed_lists
from RPAServer.RPA.index import main, get_gld_list
from RPAServer.RPA.login_oa_gld import login_oa, login_gld
from RPAServer.RPA.oa_project import OAFill
from RPAServer.RPA.rpa_config import (
    DriverManager,
    FILE_PATH_TXT,
    credentials,
    ResponseBuilder
)
from RPAServer.RPA.shouQianZhang_task import shouQianZhang1_Task, download_task_file
import RPAServer.RPA.readFile as rf

SELECTED_MODE = None  # 全局变量，记录用户选择
SELECTED_BROWSER = None
fm_title_projectName = ()  # 记录用户上传的封面文件信息 ([方案名称], 工程名称)


def choose_mode_gui():
    """弹窗让用户选择模式，阻塞直到关闭"""
    global SELECTED_MODE
    global SELECTED_BROWSER
    root = tk.Tk()
    root.title("请选择RPA脚本运行的浏览器")
    root.geometry("280x220")
    root.resizable(False, False)
    root.attributes("-topmost", True)  # 置顶

    var = tk.StringVar(value="360浏览器")
    combo = ttk.Combobox(root, textvariable=var, state="readonly", width=15)
    combo["values"] = ("Chrome", "Edge浏览器", "360浏览器")
    combo.pack(pady=15)
    SELECTED_BROWSER = var.get()

    def on_ok():
        global SELECTED_MODE
        global SELECTED_BROWSER
        SELECTED_MODE = var.get()
        SELECTED_BROWSER = var.get()
        root.destroy()

    btn = ttk.Button(root, text="确定", command=on_ok)
    btn.pack()

    # 居中
    root.update_idletasks()
    x = (root.winfo_screenwidth() - root.winfo_width()) // 2
    y = (root.winfo_screenheight() - root.winfo_height()) // 2
    root.geometry("+{}+{}".format(x, y))

    root.mainloop()


# ---------------------------------------------------------
def open_browser_with_mode():
    """拿到模式后，再打开浏览器"""
    choose_mode_gui()  # 弹窗阻塞
    try:
        driver = DriverManager.get_driver(SELECTED_BROWSER)
        driver.get(WEB_URL)

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise


# ------------------ Flask 部分 ------------------
STATIC_FOLDER_REAL_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), '..', 'static')
)
app = Flask(__name__, static_folder=STATIC_FOLDER_REAL_PATH)


# ------------------- 添加 resource_path 函数 -------------------

def resource_path(relative_path):
    """ 获取资源的绝对路径, 适用于开发环境和 PyInstaller 打包环境 """
    try:
        # PyInstaller 创建一个临时文件夹,并将路径存储在 _MEIPASS 中
        base_path = sys._MEIPASS
        print(f"DEBUG (resource_path): Running in bundled app, _MEIPASS: {base_path}")
    except Exception:
        # 未在 PyInstaller 包中运行, 使用常规路径
        # __file__ 是 RPAServer/Server/rpa_server.py
        # 我们希望 static 文件夹位于 RPAServer/static (与 .py 文件同级的 Server 目录的父目录下的 static)
        base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        print(f"DEBUG (resource_path): Running as script, base_path from __file__: {base_path}")

    # relative_path 应该是 'static'
    final_path = os.path.join(base_path, relative_path)
    print(f"DEBUG (resource_path): Trying to access: {final_path}")
    print(f"DEBUG (resource_path): Path exists: {os.path.exists(final_path)}")
    return final_path


# --------------------------------------------------------------

# 添加项目根目录到 sys.path
project_root = Path(__file__).resolve().parent.parent
sys.path.append(str(project_root))

WEB_URL = "http://127.0.0.1:9394"

# ------------------- 修改 Flask 初始化 -------------------
# 使用 resource_path 来定位 static 文件夹
# 我们要的是 'static' 文件夹本身，所以 relative_path 就是 'static'
STATIC_FOLDER_REAL_PATH = resource_path('static')
print(STATIC_FOLDER_REAL_PATH)

# 调试输出，检查路径是否正确
print(f"Attempting to use static folder at: {STATIC_FOLDER_REAL_PATH}")
if not os.path.exists(STATIC_FOLDER_REAL_PATH):
    print(f"ERROR: Static folder NOT FOUND at determined path: {STATIC_FOLDER_REAL_PATH}")
elif not os.path.isfile(os.path.join(STATIC_FOLDER_REAL_PATH, 'index.html')):
    print(f"ERROR: index.html NOT FOUND in static folder: {os.path.join(STATIC_FOLDER_REAL_PATH, 'index.html')}")
    print(f"Contents of static folder: {os.listdir(STATIC_FOLDER_REAL_PATH)}")

app = Flask(__name__, static_url_path='', static_folder=STATIC_FOLDER_REAL_PATH)


# -------------------------------------------------------


# app = Flask(__name__, static_url_path='', static_folder='../static') #  使用相对路径
# CORS(app)  # 启用 CORS
# print(f"Static folder path: {os.path.abspath(app.static_folder)}")
class BaseResponse(dict):
    def __init__(
            self,
            code: int = 200,
            message: str = "success",
            data: Optional[Any] = None,
    ):
        super().__init__(
            code=code,
            message=message,
            data=data,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )


# =================================================
# 主路由：返回前端页面（哈希路由由前端处理）
@app.route("/")
def index():
    # return send_from_directory(get_frontend_dist_path(), "index.html")
    # print(f"当前工作目录: {os.getcwd()}")  # 添加打印语句
    print(f"Serving index.html from: {app.static_folder}")
    return send_from_directory(app.static_folder, 'index.html')
    # return send_from_directory(app.static_folder, 'index.html')


# =================================================


# 验证请求数据的完整性
def validate_request(data: dict, required_keys: list) -> Optional[str]:
    """验证前端传递的数据是否符合要求"""
    if not data:
        return "请求数据不能为空"
    for key in required_keys:
        if key not in data:
            return f"缺少字段: {key}"
    return None


# POST接口: 接收账号和密码
@app.route("/api/login", methods=["POST"])
def login():
    # 获取客户端发送的 JSON 数据
    data = request.json

    # 验证请求数据完整性
    error_message = validate_request(data, ["OAusername", "OApassword", "gldUsername", "gldPassword"])
    if error_message:
        return jsonify(BaseResponse(code=500, message=error_message)), 500

    # 提取用户名和密码
    OAusername = data["OAusername"]
    OApassword = data["OApassword"]
    gldUsername = data["gldUsername"]
    gldPassword = data["gldPassword"]

    login_result = main(OAusername, OApassword, gldUsername, gldPassword, data['selectType'], SELECTED_BROWSER)
    print(f"login_result: {login_result}")
    return jsonify(login_result), 200


# 获取待办列表
@app.route("/api/getToDoList", methods=['GET'])
def get_todo_list():
    # todo_list = get_gld_list(SELECTED_BROWSER)
    completed_result = get_completed_lists(browser=SELECTED_BROWSER)
    """测试数据"""
    # todo_list = {'code': 200, 'message': '操作成功', 'data': [{'option': {'action': 'FindByKey', 'controller': 'GEPS.AppFrame.BizForms.DTDJEditPage|GEPS.AppFrame.Templates.DynamicBillEditPage|GEPS.AppFrame.BaseBill.EPBSBillEditPage|GTP.AppFrameV2.BaseBill.BillEditPage|GTP.AppFrameV2.Common.BasePage', 'args': ['1018105', 'GEPS.AppFrame.BizForms.DTDJ']}, 'url': 'http://www.gzmcgsyb.com:8888/action.ashx?modulecode=GEPS.Technology.ZXFA&taskid=28671907&tasktype=WF', 'name': '[套扣式高大模板工程安全专项施工方案][测试项目][JSFA-202502-8618][其他方案]测试', 'ID': 28671907}, {'option': {'action': 'FindByKey', 'controller': 'GEPS.AppFrame.BizForms.DTDJEditPage|GEPS.AppFrame.Templates.DynamicBillEditPage|GEPS.AppFrame.BaseBill.EPBSBillEditPage|GTP.AppFrameV2.BaseBill.BillEditPage|GTP.AppFrameV2.Common.BasePage', 'args': ['1013257', 'GEPS.Labor.Contract.LWFBHTDJ']}, 'url': 'http://www.gzmcgsyb.com:8888/action.ashx?modulecode=GEPS.Labor.Contract.LWFBHTDJModule&taskid=28671900&tasktype=WF', 'name': '[广州大学城道路改造项目标段八施工--劳务分包工程][测试项目]劳务分包合同[CECSXM[2024]2-0179]', 'ID': 28671900}, {'option': {'action': 'FindByKey', 'controller': 'GEPS.AppFrame.BizForms.DTDJEditPage|GEPS.AppFrame.Templates.DynamicBillEditPage|GEPS.AppFrame.BaseBill.EPBSBillEditPage|GTP.AppFrameV2.BaseBill.BillEditPage|GTP.AppFrameV2.Common.BasePage', 'args': ['1013256', 'GEPS.Labor.Contract.LWFBHTDJ']}, 'url': 'http://www.gzmcgsyb.com:8888/action.ashx?modulecode=GEPS.Labor.Contract.LWFBHTDJModule&taskid=28671882&tasktype=WF', 'name': '[工程施工劳务分包合同][测试项目]劳务分包合同[CECSXM[2024]2-0178]', 'ID': 28671882}, {'option': {'action': 'FindByKey', 'controller': 'GEPS.AppFrame.BizForms.DTDJEditPage|GEPS.AppFrame.Templates.DynamicBillEditPage|GEPS.AppFrame.BaseBill.EPBSBillEditPage|GTP.AppFrameV2.BaseBill.BillEditPage|GTP.AppFrameV2.Common.BasePage', 'args': ['1018117', 'GEPS.AppFrame.BizForms.DTDJ']}, 'url': 'http://www.gzmcgsyb.com:8888/action.ashx?modulecode=GEPS.Technology.ZXFA&taskid=28671692&tasktype=WF', 'name': '[C组团住宅区屋面工程专项施工方案][测试项目][JSFA-202502-8625][其他方案]测试', 'ID': 28671692}, {'option': {'action': 'FindByKey', 'controller': 'GEPS.AppFrame.BizForms.DTDJEditPage|GEPS.AppFrame.Templates.DynamicBillEditPage|GEPS.AppFrame.BaseBill.EPBSBillEditPage|GTP.AppFrameV2.BaseBill.BillEditPage|GTP.AppFrameV2.Common.BasePage', 'args': ['1018116', 'GEPS.AppFrame.BizForms.DTDJ']}, 'url': 'http://www.gzmcgsyb.com:8888/action.ashx?modulecode=GEPS.Technology.ZXFA&taskid=28671589&tasktype=WF', 'name': '[1#塔吊安装阶段应急救援预案][测试项目][JSFA-202502-8624][其他方案]测试', 'ID': 28671589}, {'option': {'action': 'FindByKey', 'controller': 'GEPS.AppFrame.BizForms.DTDJEditPage|GEPS.AppFrame.Templates.DynamicBillEditPage|GEPS.AppFrame.BaseBill.EPBSBillEditPage|GTP.AppFrameV2.BaseBill.BillEditPage|GTP.AppFrameV2.Common.BasePage', 'args': ['1013251', 'GEPS.Labor.Contract.LWFBHTDJ']}, 'url': 'http://www.gzmcgsyb.com:8888/action.ashx?modulecode=GEPS.Labor.Contract.LWFBHTDJModule&taskid=28656002&tasktype=WF', 'name': '[1#、3#、4#、7#初雨调蓄池劳务分包工程][测试项目]劳务分包合同[CECSXM[]2-0177]', 'ID': 28656002}, {'option': {'action': 'FindByKey', 'controller': 'GEPS.AppFrame.BizForms.DTDJEditPage|GEPS.AppFrame.Templates.DynamicBillEditPage|GEPS.AppFrame.BaseBill.EPBSBillEditPage|GTP.AppFrameV2.BaseBill.BillEditPage|GTP.AppFrameV2.Common.BasePage', 'args': ['1018106', 'GEPS.AppFrame.BizForms.DTDJ']}, 'url': 'http://www.gzmcgsyb.com:8888/action.ashx?modulecode=GEPS.Technology.ZXFA&taskid=28655155&tasktype=WF', 'name': '[地基与基础分部工程专项施工方案][测试项目][JSFA-202502-8619][其他方案]测试', 'ID': 28655155}]}
    # return jsonify(todo_list), 200
    return ResponseBuilder.success(data=completed_result)


# 获取已办列表
@app.route('/api/get-completed/list', methods=['GET'])
def get_Completed_List_Data():
    try:
        current_page = int(request.args.get("pageNo", 1))
        current_size = int(request.args.get("pageSize", 25))
        search = request.args.get("inputValue", '')
        completed_result = get_completed_lists(browser=SELECTED_BROWSER, index=current_page-1, size=current_size, search=search)
        return ResponseBuilder.success(data=completed_result)
    except Exception as e:
        print(f"获取已办列表失败: {str(e)}")
        return ResponseBuilder.error(message=str(e))


@app.route("/api/downloadFile", methods=["POST"])
def download_read_file():
    # data['select'] 用户选择的方案
    # data['selectType'] 方案类别
    data = request.json
    print(f"-------------请求数据：{data}--------------")
    file_path = download_zip(data['select'], SELECTED_BROWSER)
    # E:\PythonProject\download\[地基与基础分部工程专项施工方案][测试项目][JSFA-202502-8619][其他方案]测试
    read_file = OAFill(file_path, data['selectType'], data['many'], data['attachFile'], data['namePhoneDepartment'], new_fm_path=data.get("fengmian_path", ""))
    result = read_file.oa_new_open_item(browser=SELECTED_BROWSER)
    return jsonify(result), 200


def combine_login_results(*results):
    """
    根据多个登录结果的 `code` 和 `message` 拼接最终结果
    :param results: 多个登录结果 (每个结果是字典)
    :return: 合并后的结果（code 和 message 按规则拼接）
    """
    combined_message = []
    overall_code = 200  # 假设初始状态为成功

    for result in results:
        combined_message.append(result.get("message", "未知状态"))  # 拼接 message
        if result.get("code") == 500:  # 如果任意结果为失败，最终 code 为 500
            overall_code = 500
            # DriverManager.quit_driver()

    return {
        "code": overall_code,
        "message": "，".join(combined_message),  # 使用中文逗号拼接消息
        "data": ""
    }


# 保存数据到 FILE_PATH_TXT 文件
def save_to_config(data):
    ensure_file_exists()  # 确保文件存在
    # 读取现有文件内容
    lines = []
    with open(FILE_PATH_TXT, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    # 更新或添加键值对
    updated_lines = []
    existing_keys = set()
    # 处理现有行
    for line in lines:
        line = line.strip()
        if ':' in line:
            key = line.split(':', 1)[0].strip()
            existing_keys.add(key)
            # 如果这个键在新数据中存在，则更新值
            if key in data:
                updated_lines.append(f"{key}: {data[key]}\n")
            else:
                updated_lines.append(line + "\n")
    # 添加新数据中不存在的键值对
    for key, value in data.items():
        if key not in existing_keys:
            updated_lines.append(f"{key}: {value}\n")
    # 写回文件
    with open(FILE_PATH_TXT, 'w', encoding='utf-8') as f:
        f.writelines(updated_lines)


# 返回上传的临时文件路径
Upload_path = os.path.join(os.getcwd(), "uploads")
os.makedirs(Upload_path, exist_ok=True)
@app.route("/api/uploadAuthorization", methods=["POST"])
def upload_Authorization_file():
    if "file" not in request.files:
        return jsonify({"message": "没有文件", "code": 400}), 400
    file = request.files["file"]
    # 保存文件到指定目录
    file_path = os.path.join(Upload_path, file.filename)
    try:
        # 检查文件是否存在，如果存在则删除
        if os.path.exists(file_path):
            os.remove(file_path)
        # 保存新文件
        file.save(file_path)
        return jsonify({"message": "操作成功", "code": 200, "path": file_path}), 200
    except Exception as e:
        print(f"文件操作失败: {e}")
        return jsonify({"message": f"文件操作失败: {str(e)}", "code": 500}), 500


@app.route("/api/uploadFengMian", methods=["POST"])
def upload_FM_file():
    if "file" not in request.files:
        return jsonify({"message": "没有文件", "code": 400}), 400
    file = request.files["file"]
    # 存临时文件
    tmp_file_path = os.path.join(Upload_path, '封面文件.pdf')
    if os.path.exists(tmp_file_path):
        os.remove(tmp_file_path)
    file.save(tmp_file_path)
    new_path = tmp_file_path
    try:
        # 要求用文件里的方案名称来命名，若有多个方案名称则命名为封面文件
        reader = rf.readFile()
        global fm_title_projectName
        fm_title_projectName = reader.process_file(tmp_file_path)
        if not fm_title_projectName[0] or not fm_title_projectName[1]:
            return jsonify({"code": 400, "message": "封面文件有误"}), 200
        if len(fm_title_projectName[0]) == 1:
            new_name = f"{fm_title_projectName[0][0]}.pdf"
            new_path = os.path.join(Upload_path, new_name)
            # 检查文件是否存在，如果存在则删除
            if os.path.exists(new_path):
                os.remove(new_path)
            os.rename(tmp_file_path, new_path)
        return jsonify({"message": "操作成功", "code": 200, "path": new_path}), 200
    except Exception as e:
        print(f"文件操作失败: {e}")
        return jsonify({"message": f"文件操作失败: {str(e)}", "code": 500}), 500


# 提取封面文件验证逻辑为单独函数
def validate_cover_file(data):
    """
    验证封面文件的有效性，包括路径检查、文件存在性验证和解析
    返回 (success, result)，其中success为布尔值，result为成功时的fm_path，失败时的(error_response, status_code)元组
    """
    global fm_title_projectName
    fm_path = data.get("fengmian_path", "")  # 封面路径
    
    # 如果fm_title_projectName为空，则需要解析封面文件
    if len(fm_title_projectName) == 0:
        # 检查路径是否为空
        if not fm_path:
            return False, (jsonify({"code": 400, "message": "封面文件路径不能为空"}), 200)
        # 检查文件是否存在
        if not os.path.exists(fm_path):
            print(f"错误：封面文件不存在: {fm_path}")
            return False, (jsonify({"code": 400, "message": f"该路径下封面文件不存在: {os.path.basename(fm_path)}"}), 200)
        # 尝试解析文件
        reader = rf.readFile()
        try:
            fm_title_projectName = reader.process_file(fm_path)
        except Exception as e:
            print(f"解析封面文件时出错: {str(e)}")
            return False, (jsonify({"code": 400, "message": f"解析封面文件失败: {str(e)}"}), 200)
    print('封面文件名称', fm_title_projectName)
    # 验证解析结果
    if fm_title_projectName is None:
        return False, (jsonify({"code": 400, "message": "无法解析封面文件"}), 200)
    if not isinstance(fm_title_projectName, tuple) or len(fm_title_projectName) != 2:
        return False, (jsonify({"code": 400, "message": "封面文件格式不正确"}), 200)
    if not fm_title_projectName[0] or not fm_title_projectName[1]:
        return False, (jsonify({"code": 400, "message": "封面文件内容不完整"}), 200)
    return True, fm_path

# 提取授权文件验证
def validate_authorization_file(data):
    """
    验证授权文件的有效性，包括路径检查、文件存在性验证
    返回 (success, result)，其中success为布尔值，result为成功时的authorization_path，失败时的(error_response, status_code)元组
    """
    authorization_path = data.get("authorization_path", "")  # 授权文件路径
    # 检查路径是否为空
    if not authorization_path:
        return False, (jsonify({"code": 400, "message": "授权文件路径不能为空"}), 200)
    # 检查文件是否存在
    if not os.path.exists(authorization_path):
        print(f"错误：授权文件不存在: {authorization_path}")
        return False, (jsonify({"code": 400, "message": f"该路径下授权文件不存在: {os.path.basename(authorization_path)}"}), 200)
    return True, authorization_path

@app.route("/api/login-system", methods=["POST"])
def login_oa_and_gld():
    try:
        data = request.json
        credentials.set_credentials(data["OAusername"], data["OApassword"], data["gldUsername"], data["gldPassword"])
        # 保存配置信息
        save_to_config(data)
        match data['selectType']:
            case ['2'] | ['3', '3-1'] | ['3', '3-2'] | ['3', '3-3'] | ['3', '3-4']:
                # 一般流程 四类
                success, result = validate_authorization_file(data)
                if not success:
                    return result
                oa = login_oa(SELECTED_BROWSER)
                gld = login_gld(SELECTED_BROWSER)
                return combine_login_results(oa, gld)
            case ['1', '1-1']:
                # 手签章流程1 ----- 先读取封面文件字段，并和gld系统的已办事项进行匹配，下载对应任务流程单；如果没找到匹配的，由用户进行选择
                success, result = validate_cover_file(data)
                if not success:
                    return result
                fm_path = result  # 验证成功时，result为fm_path
                oa = login_oa(SELECTED_BROWSER)
                gld = login_gld(SELECTED_BROWSER)
                # 查找对应gld流程中是否有项目的字段
                flag, lists = shouQianZhang1_Task(SELECTED_BROWSER, data=data, fmList=fm_title_projectName)
                
                if flag:
                    namePhoneDepartment = {
                        "phone": data.get("phone", ""),  # 电话
                        "name": data.get("handled", ""),  # 经办人
                        "department": data.get("department", "")  # 部门
                    }
                    read_file = OAFill(fm_path, data['selectType'], data['many'], data.get("attachFile", ""), namePhoneDepartment, fm_title_projectName, lists)
                    result = read_file.oa_new_open_item(SELECTED_BROWSER)
                    return jsonify(result), 200
                else:
                    return ResponseBuilder.success(data=lists)
            case ['1', '1-2']:
                # 手签章流程2 - 直接执行
                success, result = validate_cover_file(data)
                if not success:
                    return result
                fm_path = result  # 验证成功时，result为fm_path
                oa = login_oa(SELECTED_BROWSER)
                namePhoneDepartment = {
                    "phone": data.get("phone", ""),  # 电话
                    "name": data.get("handled", ""),  # 经办人
                    "department": data.get("department", "")  # 部门
                }
                read_file = OAFill(fm_path, data['selectType'], data['many'], data.get("attachFile", ""), namePhoneDepartment, fm_title_projectName)
                result = read_file.oa_new_open_item(SELECTED_BROWSER)
                return jsonify(result), 200
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"code": 500, "message": str(e)}


# 手签章执行
@app.route("/api/hand-signature", methods=["POST"])
def hand_signature():
    data = request.json
    try:
        fm_path = data.get("fengmian_path", "")  # 封面路径
        # 检查fm_title_projectName是否有效
        global fm_title_projectName
        if fm_title_projectName is None:
            return ResponseBuilder.error(message="封面文件信息未初始化")
        if not isinstance(fm_title_projectName, tuple) or len(fm_title_projectName) != 2:
            return ResponseBuilder.error(message="封面文件格式不正确")
        if not fm_title_projectName[0] or not isinstance(fm_title_projectName[0], list):
            return ResponseBuilder.error(message="封面文件缺少标题信息")
        # 检查data['select']是否存在且为列表
        if 'select' not in data or not isinstance(data['select'], list):
            return ResponseBuilder.error(message="缺少有效的选择数据")
            
        approval_list = []
        for index, item in enumerate(data['select']):
            approval_path = download_task_file(SELECTED_BROWSER, item, fm_title_projectName[0][index])
            approval_list.append(approval_path)
        read_file = OAFill(fm_path, data['selectType'], data['many'], data['attachFile'], data['namePhoneDepartment'], fm_title_projectName, approval_list)
        result = read_file.oa_new_open_item(browser=SELECTED_BROWSER)
        return jsonify(result), 200

    except Exception as e:
        import traceback
        traceback.print_exc()
        return ResponseBuilder.error(message=f"操作失败: {str(e)}")


# 编辑OA模板
# @app.route("/api/edit/oa-template", methods=["POST"])
# def edit_oa_template():
#     try:
#         data = request.json
#         print(data["editType"])
#     except Exception as e:
#         return {"code": 500, "message": str(e)}


# 退出进程
@app.route("/api/exit-process", methods=["GET"])
def exit_process():
    try:
        # 1. 关闭浏览器驱动
        DriverManager.quit_driver()
        
        # 2. 查找并终止所有占用9394端口的进程
        for conn in psutil.net_connections():
            if conn.laddr.port == 9394 and conn.status == 'LISTEN':
                try:
                    proc = psutil.Process(conn.pid)
                    print(f"终止占用端口9394的进程: {proc.pid} ({proc.name()})")
                    proc.terminate()
                    proc.wait(timeout=2)
                    if proc.is_running():
                        proc.kill()
                except Exception as e:
                    print(f"终止进程失败: {e}")
        
        # 3. 结束当前Flask进程
        pid = os.getpid()  # 当前进程
        me = psutil.Process(pid)
        print(f"终止主进程: {pid}")
        
        # 先结束所有子进程
        for child in me.children(recursive=True):
            try:
                child.terminate()
                child.wait(timeout=1)
            except:
                pass
        
        # 最后结束主进程
        me.terminate()
        me.wait(timeout=3)
        # 如果还在就强制终止
        if me.is_running():
            me.kill()
            
        return ResponseBuilder.success(message=f"操作成功，所有进程已终止")
    except Exception as e:
        print(f"退出进程时出错: {e}")
        return ResponseBuilder.error(message=f"操作失败: {e}")


# 工具函数：确保文件存在
def ensure_file_exists():
    if not os.path.exists(FILE_PATH_TXT):
        open(FILE_PATH_TXT, 'w').close()  # 创建空文件


# 获取配置文件的信息
@app.route('/api/get-data', methods=['GET'])
def get_Config_Data():
    try:
        ensure_file_exists()  # 确保文件存在
        config_data = {}
        if os.path.exists(FILE_PATH_TXT):
            with open(FILE_PATH_TXT, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and ':' in line:
                        key, value = line.split(':', 1)
                        key = key.strip()
                        value = value.strip()
                        config_data[key] = value
        return jsonify({"code": 200, "message": "获取配置数据成功", "data": config_data}), 200
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"code": 500, "message": f"读取配置数据失败: {str(e)}", "data": {}}), 500





#  打开浏览器
def open_web():
    try:
        driver = DriverManager.get_driver()
        driver.get(WEB_URL)
    except Exception as e:
        print(f"浏览器打开失败: {e}")


# 启动 Flask 应用的函数
def run_flask():
    app.run(debug=False, port=9394, host="0.0.0.0")  # 这里确保debug关闭以减少线程冲突


# 错误处理：处理所有未定义的错误并返回统一响应
@app.errorhandler(Exception)
def handle_global_error(e):
    return jsonify(BaseResponse(code=500, message="服务器内部错误", data=str(e))), 500


# 启动 Flask 服务
if __name__ == "__main__":
    try:
        # 启动 Flask 的线程，设置为守护线程
        flask_thread = Thread(target=run_flask, daemon=True)
        flask_thread.start()
        
        # 延迟 3 秒后打开浏览器
        time.sleep(3)
        open_browser_with_mode()
        
        # 保持主线程运行，等待退出
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("用户中断程序。正在退出...")
        exit_process()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"程序启动失败: {str(e)}")
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("程序崩溃", f"程序启动失败！\n\n错误信息: {str(e)}")
            root.destroy()
        except:
            pass
        exit(1)
