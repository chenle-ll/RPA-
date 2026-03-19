import urllib
from RPAServer.RPA.rpa_config import (
    DriverManager,
    inject_credentials,
    CredentialsConfig,
    ResponseBuilder,
)
from RPAServer.RPA.common import post_request, montage_to_do_url, DownloadBox
from functools import cache
import tkinter as tk
from RPAServer.RPA.readFile import extractFile
import urllib.parse

# import requests.cookies
GET_LIST_URL = "http://www.gzmcgsyb.com:8888/Workflow/action.ashx"
cookies_dict = None
base_folder = "download"  # 指定下载的基础文件夹
down_file_name = ""
root = None


@inject_credentials
def get_gld_lists(browser=None, credentials=None):
    driver = DriverManager.get_driver(browser)
    # 切换到第一个分页, 广联达首页
    driver.switch_to.window(driver.window_handles[2])

    # 获取页面所有cookie
    cookies = driver.get_cookies()
    global cookies_dict
    cookies_dict = {cookie["name"]: cookie["value"] for cookie in cookies}
    # print("--------------------")
    # print(f"cookie:::{cookies_dict}")

    # 合并name和value
    """

    待办： controller=GTP.Workflow.TaskMessage.TaskMessage&action=QueryTaskList&args=%5B%7B%22queryEntity%22%3A%22GTP.Workflow.TaskMessage.TaskMessageQuery%22%2C%22index%22%3A0%2C%22size%22%3A25%2C%22namedSQL%22%3A%22GTP.Workflow.NamedSQL.List_TodoTasks%22%2C%22properties%22%3A%5B%5D%2C%22fieldList%22%3A%5B%22ID%22%2C%22FlowID%22%2C%22UnitCode%22%2C%22ExecutorFullID%22%2C%22Key1%22%2C%22Data1%22%2C%22Data2%22%2C%22PlatformID%22%2C%22SourceID%22%2C%22ExecutorDeptName%22%2C%22CreatorFullName%22%2C%22CExecutorName%22%2C%22ModuleFullCode%22%2C%22Priority%22%2C%22SourceAction%22%2C%22Name%22%2C%22HotKey%22%2C%22SponsorFullName%22%2C%22DeptName%22%2C%22SponsorDeptName%22%2C%22SponsorName%22%2C%22CreatorDeptName%22%2C%22CreatorName%22%2C%22ExecutorFullName%22%2C%22ExecutorName%22%2C%22CCName%22%2C%22SponsoTime%22%2C%22StarTime%22%2C%22EndTime%22%2C%22LimitTime%22%2C%22ProcessName%22%2C%22UnitName%22%2C%22Status%22%2C%22OperCode%22%2C%22Type%22%2C%22MessageKind%22%2C%22OpenTime%22%2C%22CreatorFullID%22%2C%22ExpandStringField1%22%5D%2C%22orders%22%3A%5B%7B%22propertyName%22%3A%22StarTime%22%2C%22isDesc%22%3Atrue%2C%22cultrueKey%22%3A%22zh_CN%22%7D%5D%7D%5D
    已办： controller=GTP.Workflow.TaskMessage.TaskMessage&action=QueryTaskList&args=%5B%7B%22queryEntity%22%3A%22GTP.Workflow.TaskMessage.TaskMessageQuery%22%2C%22index%22%3A0%2C%22size%22%3A25%2C%22namedSQL%22%3A%22GTP.Workflow.NamedSQL.List_TodoTasks%22%2C%22properties%22%3A%5B%5D%2C%22fieldList%22%3A%5B%22ID%22%2C%22FlowID%22%2C%22UnitCode%22%2C%22ExecutorFullID%22%2C%22Key1%22%2C%22Data1%22%2C%22Data2%22%2C%22PlatformID%22%2C%22SourceID%22%2C%22ExecutorDeptName%22%2C%22CreatorFullName%22%2C%22CExecutorName%22%2C%22ModuleFullCode%22%2C%22Priority%22%2C%22SourceAction%22%2C%22Name%22%2C%22HotKey%22%2C%22SponsorFullName%22%2C%22DeptName%22%2C%22SponsorDeptName%22%2C%22SponsorName%22%2C%22CreatorDeptName%22%2C%22CreatorName%22%2C%22ExecutorFullName%22%2C%22ExecutorName%22%2C%22CCName%22%2C%22SponsoTime%22%2C%22StarTime%22%2C%22EndTime%22%2C%22LimitTime%22%2C%22ProcessName%22%2C%22UnitName%22%2C%22Status%22%2C%22OperCode%22%2C%22Type%22%2C%22MessageKind%22%2C%22OpenTime%22%2C%22CreatorFullID%22%2C%22ExpandStringField1%22%5D%2C%22orders%22%3A%5B%7B%22propertyName%22%3A%22StarTime%22%2C%22isDesc%22%3Atrue%2C%22cultrueKey%22%3A%22zh_CN%22%7D%5D%7D%5D

    """

    get_list_data = "controller=GTP.Workflow.TaskMessage.TaskMessage&action=QueryTaskList&args=%5B%7B%22queryEntity%22%3A%22GTP.Workflow.TaskMessage.TaskMessageQuery%22%2C%22index%22%3A0%2C%22size%22%3A25%2C%22namedSQL%22%3A%22GTP.Workflow.NamedSQL.List_TodoTasks%22%2C%22properties%22%3A%5B%5D%2C%22fieldList%22%3A%5B%22ID%22%2C%22FlowID%22%2C%22UnitCode%22%2C%22ExecutorFullID%22%2C%22Key1%22%2C%22Data1%22%2C%22Data2%22%2C%22PlatformID%22%2C%22SourceID%22%2C%22ExecutorDeptName%22%2C%22CreatorFullName%22%2C%22CExecutorName%22%2C%22ModuleFullCode%22%2C%22Priority%22%2C%22SourceAction%22%2C%22Name%22%2C%22HotKey%22%2C%22SponsorFullName%22%2C%22DeptName%22%2C%22SponsorDeptName%22%2C%22SponsorName%22%2C%22CreatorDeptName%22%2C%22CreatorName%22%2C%22ExecutorFullName%22%2C%22ExecutorName%22%2C%22CCName%22%2C%22SponsoTime%22%2C%22StarTime%22%2C%22EndTime%22%2C%22LimitTime%22%2C%22ProcessName%22%2C%22UnitName%22%2C%22Status%22%2C%22OperCode%22%2C%22Type%22%2C%22MessageKind%22%2C%22OpenTime%22%2C%22CreatorFullID%22%2C%22ExpandStringField1%22%5D%2C%22orders%22%3A%5B%7B%22propertyName%22%3A%22StarTime%22%2C%22isDesc%22%3Atrue%2C%22cultrueKey%22%3A%22zh_CN%22%7D%5D%7D%5D"

    # 获取代办列表
    try:
        to_do_list_json = post_request(GET_LIST_URL, get_list_data, cookies_dict, 2)[
            "Data"
        ]["Entities"]

        # 生成文件列表连接以及参数
        file_url_list = list(map(montage_to_do_url, to_do_list_json))
        driver.switch_to.window(driver.window_handles[0])
        return ResponseBuilder.success(data=file_url_list)

    except Exception as e:
        return ResponseBuilder.error(message=str(e))


def download_zip(data, browser):
    from RPAServer.RPA.index import switch_to_window_by_title
    
    driver = DriverManager.get_driver(browser)
    # 切换到第二个分页, 广联达首页
    switch_to_window_by_title(driver, '管理平台')

    global root
    print(f"tk============={root}")
    if not root:
        print(11111111)
        root = tk.Tk()
    print(f"tk============={root}")
    # print(f"请求参数： {data}")
    to_do_name = data["name"]
    taskid = data["ID"]
    tasktype = "WF"

    # global cookies_dict
    # # cookies_dict = {'.ASPXAUTH': 'DCB78DE76FC00C10BE592B274F1605EEF259AE2AE0EC1B6F3B895AAD26D414C5686359381A874BAFA329044A6FBB5D8066531A7DE6BE9E1BAB2431A5092A1A01A361247D5B699E65CA81540548B815CB9B4358040C61E94792C31CD654F1A0AB29944505AFFC04F46BB80AA4541C0D7C7F2A7F1505F84ADC7B41B1D4F3EEECEC', 'orgFilterChkValues': '', 'portal_default_menu_name_8398': '%E9%A1%B9%E7%9B%AE%E7%AE%A1%E7%90%86', 'ASP.NET_SessionId': '104iagvhsxwhduk0hdtu5cgc', 'GTP_IdServer_LangID': '2052'}
    # cookies_dict = {'.ASPXAUTH': '9AFE351BDDDA16302FB73B548976D0C9357950E87E044CF74CEC5596D2E2BEC6B91C0B672C9EFEA69BE11C53DBECB48984DFAEC25A817C7DA84BF97AE9D584BE776A9163DD930F6D2164BE6331CF5918ABDF6C1D07E1ABAC8212A20A21ACDB5ADD01EB79453F5523590EB7FB9DB7729C74C290EE97A5293A1FB460D5AA1A9398', 'orgFilterChkValues': '', 'portal_default_menu_name_8398': '%E9%A1%B9%E7%9B%AE%E7%AE%A1%E7%90%86', 'ASP.NET_SessionId': 'ermcv01dm1wrcyf0vfohux05', 'GTP_IdServer_LangID': '2052'}
    # print(f"cookie:::::{cookies_dict}")

    file_list = post_request(data["url"], data["option"], cookies_dict, 1)
    # print(file_list)

    module_code = file_list["Data"]["ModuleCode"]

    downfile_code = file_list["Data"]["Code"]
    downfile_ID = file_list["Data"]["ID"]
    downfile_type = file_list["Data"]["__type"]
    downfile_url = "http://www.gzmcgsyb.com:8888"

    File_id_list = [str(item["FileID"]) for item in file_list["Data"]["Attachs"]]
    file_edit_guid = [str(item["ViewGuid"]) for item in file_list["Data"]["Attachs"]]
    file_name = [str(item["Name"]) for item in file_list["Data"]["Attachs"]]

    # 在这里区分封面最新、方案最新 Bill-id
    

    id_string = "⿴".join(File_id_list) + "⿴"
    guid_string = "⿴".join(file_edit_guid) + "⿴"
    name_string = "⿴".join(file_name) + "⿴"

    print(id_string)

    # 拼接下载参数
    download_option = {
        "controller": "GEPS.FileFrame.FileProcessPage",
        "action": "ProccessFilesToZip",
        "args": [
            downfile_code,
            downfile_ID,
            downfile_type,
            id_string,
            guid_string,
            name_string,
            downfile_url,
        ],
    }
    # print(download_option)
    root.title("选择待办事项")
    root.geometry("400x300")  # 设置窗口大小

    download_user_selected = DownloadBox(root)
    download_zip_url = f"http://www.gzmcgsyb.com:8888/action.ashx?modulecode={module_code}&taskid={taskid}&tasktype={tasktype}"
    print(f"请求连接：{download_zip_url}")
    print("请求后台压缩文件中...")

    global todo_folder
    todo_folder = to_do_name  # 指定待办名称的文件夹
    download_user_selected.download_url(
        download_zip_url, download_option, cookies_dict, base_folder, todo_folder
    )
    root.mainloop()
    global down_file_name
    down_file_name = download_user_selected.get_download_file_name()
    # reading_file()
    return unzip()

    # download_zip_url = f"http://www.gzmcgsyb.com:8888/action.ashx?modulecode={module_code}&taskid={taskid}&tasktype={tasktype}"


# 解压文件
def unzip():
    global root
    read_file = extractFile(root, base_folder, todo_folder, down_file_name)
    file_path = read_file.extract_zip()
    root.mainloop()
    root = None
    return file_path


# 获取已办流程列表
def get_completed_lists(browser=None, credentials=None, index=0, size=25, search=''):
    # 局部导入，避免循环导入
    from RPAServer.RPA.index import switch_to_window_by_title
    
    global cookies_dict
    driver = DriverManager.get_driver(browser)
    switch_to_window_by_title(driver, '管理平台')
    if cookies_dict is None:
        try:
            cookies = driver.get_cookies()
            cookies_dict = {cookie["name"]: cookie["value"] for cookie in cookies}
        except Exception as e:
            print(f"获取cookie失败: {str(e)}")
            return ResponseBuilder.error(message=f"获取cookie失败: {str(e)}")

    global get_list_data
    if search:
        kw = urllib.parse.quote(f"'%{search}%'", safe='')  # 编码
        get_list_data = f'controller=GTP.Workflow.TaskMessage.TaskMessage&action=QueryTaskList&args=%5B%7B%22queryEntity%22%3A%22GTP.Workflow.TaskMessage.TaskMessageQuery%22%2C%22index%22%3A{index}%2C%22size%22%3A{size}%2C%22namedSQL%22%3A%22GTP.Workflow.NamedSQL.List_ProcessedTasks%22%2C%22filters%22%3A%22%7B%5C%22Groups%5C%22%3A%5B%7B%5C%22Groups%5C%22%3A%5B%7B%5C%22Oprate%5C%22%3A%20%5C%22%E5%B9%B6%E4%B8%94%5C%22%2C%5C%22Items%5C%22%3A%5B%7B%5C%22Oprate%5C%22%3A%20%5C%22%E6%88%96%E8%80%85%5C%22%2C%5C%22Property%5C%22%3A%20%5C%22task.F_NAME%5C%22%2C%20%5C%22ValueOprate%5C%22%3A%20%5C%22%E5%8C%B9%E9%85%8D%5C%22%2C%5C%22Value%5C%22%3A%20%5C%22{kw}%5C%22%7D%2C%7B%5C%22Oprate%5C%22%3A%20%5C%22%E6%88%96%E8%80%85%5C%22%2C%5C%22Property%5C%22%3A%20%5C%22task.F_CREATOR_NAME%5C%22%2C%20%5C%22ValueOprate%5C%22%3A%20%5C%22%E5%8C%B9%E9%85%8D%5C%22%2C%5C%22Value%5C%22%3A%20%5C%22{kw}%5C%22%7D%2C%7B%5C%22Oprate%5C%22%3A%20%5C%22%E6%88%96%E8%80%85%5C%22%2C%5C%22Property%5C%22%3A%20%5C%22task.F_EXECUTOR_NAME%5C%22%2C%20%5C%22ValueOprate%5C%22%3A%20%5C%22%E5%8C%B9%E9%85%8D%5C%22%2C%5C%22Value%5C%22%3A%20%5C%22{kw}%5C%22%7D%2C%7B%5C%22Oprate%5C%22%3A%20%5C%22%E6%88%96%E8%80%85%5C%22%2C%5C%22Property%5C%22%3A%20%5C%22task.F_EXPAND_SFIELD1%5C%22%2C%20%5C%22ValueOprate%5C%22%3A%20%5C%22%E5%8C%B9%E9%85%8D%5C%22%2C%5C%22Value%5C%22%3A%20%5C%22{kw}%5C%22%7D%2C%7B%5C%22Oprate%5C%22%3A%20%5C%22%E6%88%96%E8%80%85%5C%22%2C%5C%22Property%5C%22%3A%20%5C%22task.F_MODULE_FNAME%5C%22%2C%20%5C%22ValueOprate%5C%22%3A%20%5C%22%E5%8C%B9%E9%85%8D%5C%22%2C%5C%22Value%5C%22%3A%20%5C%22{kw}%5C%22%7D%5D%7D%5D%7D%5D%7D%22%2C%22properties%22%3A%5B%5D%2C%22fieldList%22%3A%5B%22ID%22%2C%22FlowID%22%2C%22UnitCode%22%2C%22ExecutorFullID%22%2C%22Key1%22%2C%22Data1%22%2C%22Data2%22%2C%22PlatformID%22%2C%22SourceID%22%2C%22ExecutorDeptName%22%2C%22CreatorFullName%22%2C%22CExecutorName%22%2C%22ModuleFullCode%22%2C%22Priority%22%2C%22SourceAction%22%2C%22Name%22%2C%22HotKey%22%2C%22SponsorFullName%22%2C%22DeptName%22%2C%22SponsorDeptName%22%2C%22SponsorName%22%2C%22CreatorDeptName%22%2C%22CreatorName%22%2C%22ExecutorFullName%22%2C%22ExecutorName%22%2C%22CCName%22%2C%22SponsoTime%22%2C%22StarTime%22%2C%22EndTime%22%2C%22LimitTime%22%2C%22ProcessName%22%2C%22UnitName%22%2C%22Status%22%2C%22OperCode%22%2C%22Type%22%2C%22MessageKind%22%2C%22OpenTime%22%2C%22CreatorFullID%22%2C%22ExpandStringField1%22%5D%2C%22orders%22%3A%5B%7B%22propertyName%22%3A%22StarTime%22%2C%22isDesc%22%3Atrue%2C%22cultrueKey%22%3A%22zh_CN%22%7D%5D%7D%5D'
    else:
        get_list_data = f"start={index * size}&limit={size}&controller=GTP.Workflow.TaskMessage.TaskMessage&action=QueryTaskList&args=%5B%7B%22queryEntity%22%3A%22GTP.Workflow.TaskMessage.TaskMessageQuery%22%2C%22index%22%3A{index}%2C%22size%22%3A{size}%2C%22namedSQL%22%3A%22GTP.Workflow.NamedSQL.List_ProcessedTasks%22%2C%22properties%22%3A%5B%5D%2C%22fieldList%22%3A%5B%22ID%22%2C%22FlowID%22%2C%22UnitCode%22%2C%22ExecutorFullID%22%2C%22Key1%22%2C%22Data1%22%2C%22Data2%22%2C%22PlatformID%22%2C%22SourceID%22%2C%22ExecutorDeptName%22%2C%22CreatorFullName%22%2C%22CExecutorName%22%2C%22ModuleFullCode%22%2C%22Priority%22%2C%22SourceAction%22%2C%22Name%22%2C%22HotKey%22%2C%22SponsorFullName%22%2C%22DeptName%22%2C%22SponsorDeptName%22%2C%22SponsorName%22%2C%22CreatorDeptName%22%2C%22CreatorName%22%2C%22ExecutorFullName%22%2C%22ExecutorName%22%2C%22CCName%22%2C%22SponsoTime%22%2C%22StarTime%22%2C%22EndTime%22%2C%22LimitTime%22%2C%22ProcessName%22%2C%22UnitName%22%2C%22Status%22%2C%22OperCode%22%2C%22Type%22%2C%22MessageKind%22%2C%22OpenTime%22%2C%22CreatorFullID%22%2C%22ExpandStringField1%22%5D%2C%22orders%22%3A%5B%7B%22propertyName%22%3A%22StarTime%22%2C%22isDesc%22%3Atrue%2C%22cultrueKey%22%3A%22zh_CN%22%7D%5D%7D%5D"
    try:
        to_do_list_json = post_request(GET_LIST_URL, get_list_data, cookies_dict, 2)[
            "Data"
        ]
        to_do_list_data =  to_do_list_json["Entities"]       # 当前页的列表数据
        to_do_list_total = to_do_list_json["TotalCount"]     # 已办总数量
        # 生成文件列表连接以及参数
        file_url_list = list(map(montage_to_do_url, to_do_list_data))
        switch_to_window_by_title(driver, 'RPA操作界面')
        return { 'data': file_url_list, 'total': to_do_list_total }
    except Exception as e:
        return ResponseBuilder.error(message=str(e))

