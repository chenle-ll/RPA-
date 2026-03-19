import os
import requests
from RPAServer.RPA.gld_project import get_completed_lists
from selenium.webdriver.common.by import By
from RPAServer.RPA.index import switch_to_window_by_title
from RPAServer.RPA.rpa_config import DriverManager, inject_credentials
from RPAServer.RPA.common import post_request

SOURCE_LOGIN_URL = "https://oa.gzmcg.com/seeyon/index.jsp"
# https://oa.gzmcg.com/seeyon/main.do?method=main 已登录
GLD_LOGIN_URL = "http://www.gzmcgsyb.com:8888/"
cookies_dict = None


@inject_credentials
def shouQianZhang1_Task(browser=None, credentials=None, *, data=None, fmList):
    print('手签章流程1')
    driver = DriverManager.get_driver(browser)
    switch_to_window_by_title(driver, '管理平台')
    cookies = driver.get_cookies()
    global cookies_dict
    cookies_dict = {cookie["name"]: cookie["value"] for cookie in cookies}
    fm_name, projectName = fmList
    # 匹配到的任务意见表的数量
    count, approval_list = 0, []
    for name in fm_name:
        search = f"[{name}][{projectName}]"
        # 获取已办流程列表，并与封面文件进行匹配，直接下载
        completed_result = get_completed_lists(browser=browser, search=search)
        if completed_result['total'] != 0:
            count += 1
            approval_path = download_task_file(browser, completed_result['data'][0], name)
            approval_list.append(approval_path)
    else:
        # 匹配到了与封面文件对应数量的审批流程单，返回审批表路径列表
        if count == len(fm_name):
            return (True, approval_list)
        else:
            # 未匹配到与封面文件对应的审批流程单，由用户选择下载，返回已办事项列表
            print('没匹配到，由用户选择')
            completed_result = get_completed_lists(browser=browser)
            switch_to_window_by_title(driver, 'RPA操作界面')
            completed_result['count'] = len(fm_name)
            return (False, completed_result)




# 下载任务处理意见表并返回路径
def download_task_file(browser, file, file_name):
    modulecode =  file.get('ModuleFullCode') or file['option']['args'][1]
    driver = DriverManager.get_driver(browser)
    GET_FILE_URL = f"http://www.gzmcgsyb.com:8888/action.ashx?modulecode={modulecode}"
    post_data = {
        'controller': 'GTP.Workflow.TaskMessage.TaskMessage',
        'action': 'GetTaskURL',
        'args': [file["ID"]]
    }
    taskID = post_request(GET_FILE_URL, post_data, cookies_dict, 1)["Data"]["taskID"]
    # 打开 任务处理意见 页面
    Download_FILE_URL = f'http://www.gzmcgsyb.com:8888/Workflow/Workflow_FlowStepReport.aspx?taskID={taskID}'
    # 保存当前窗口
    main_window = driver.current_window_handle
    # 新开标签页并直接打开下载页面
    driver.execute_script(f"window.open('{Download_FILE_URL}');")
    # 切换到新窗口
    driver.switch_to.window(driver.window_handles[-1])

    driver.implicitly_wait(10)
    printPageFrame = driver.find_element(By.XPATH, '//*[@id="frmWorkflowFlowStepFrame"]')
    driver.switch_to.frame(printPageFrame)
    # 查看下载文件的文件参数
    input_element = driver.find_element(By.XPATH, '//input[@name="__beanName"]')
    fileId = input_element.get_attribute("value")
    cachedId = driver.find_element(By.XPATH, '//input[@name="report1_cachedId"]').get_attribute("value")
    reportParamsId = driver.find_element(By.XPATH, '//input[@name="reportParamsId"]').get_attribute("value")
    pdf_URL = f'http://www.gzmcgsyb.com:8892/gtpReportService/reportServlet?action=6&file={fileId}&columns=0&srcType=defineBean&reportParamsId={reportParamsId}&cachedId={cachedId}&expStyle=text&paged=0'
    # print('pdf_URL',pdf_URL)
    # 下载任务处理意见表
    approval_path = os.path.join(os.getcwd(), "uploads", f'{file_name}审批流程单.pdf')
    try:
        if cookies_dict:
            response = requests.get(pdf_URL, cookies=cookies_dict, stream=True)
        # print("响应头 Content-Type:", response.headers.get("Content-Type"))
        if response.status_code == 200:
            with open(approval_path, "wb") as f:
                # 分块写入文件，处理大文件
                total_size = 0
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        chunk_size_written = f.write(chunk)
                        total_size += chunk_size_written
            # print(f"文件已保存到：{approval_path}，总大小: {total_size} 字节")
            # 验证文件是否存在且大小合理
            if os.path.exists(approval_path):
                file_size = os.path.getsize(approval_path)
                if file_size == 0:
                    print("警告：保存的文件为空")
                elif file_size < 1000:  # 小于1KB可能是错误信息
                    print("警告：保存的文件大小异常小，可能不是有效的PDF")
            return approval_path
        else:
            print(f"下载文件失败，HTTP状态码: {response.status_code}，响应内容: {response.text}")
    except Exception as e:
        print(f"下载文件时出现异常: {str(e)}")
    finally:
        # 关闭下载窗口
        driver.close()
        # 切回主窗口
        driver.switch_to.window(main_window)

        