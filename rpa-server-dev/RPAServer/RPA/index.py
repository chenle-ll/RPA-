# from .fangan import selenium_login, reading_file
# from GMCOA import login_oa
# from RPA.GMCOA import login_oa  # 使用绝对导入
from RPAServer.RPA.login_oa_gld import login_oa, login_gld
from RPAServer.RPA.rpa_config import credentials, DriverManager
from RPAServer.RPA.gld_project import get_gld_lists
from urllib.parse import urlparse
# 检查路径是否正确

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
            DriverManager.quit_driver()

    return {
        "code": overall_code,
        "message": "，".join(combined_message),  # 使用中文逗号拼接消息
        "data": ""
    }

# 判断是否存在页面
def judge_url(target_url):
    driver = DriverManager.get_driver()

    # 获取所有标签页的句柄列表
    window_handles = driver.window_handles

    # 遍历所有标签页处理逻辑
    for handle in window_handles:
        driver.switch_to.window(handle)  # 切换到当前标签页

        # 解析当前页面的 URL 并获取域名
        current_url = driver.current_url
        parsed_url = urlparse(current_url)
        current_domain = parsed_url.netloc

        # 比较域名
        if current_domain == target_url:
            # 存在
            return True
        else:
            # 不存在
            return False

# def go_web1(oa_data):
#     driver = DriverManager.get_driver()
#     if not oa_data['code'] == 200:
#         driver.switch_to.window(driver.window_handles[1])
#         return False

def main(oa_username: str, oa_password: str, gld_username,gld_password, selectType, browser: str):
    credentials.set_credentials(oa_username, oa_password, gld_username, gld_password)
    # driver = DriverManager.get_driver()
    # window_handles = driver.window_handles
    # 第一页是前端页面，第二页OA，第三页广联达
    print(f"用户已选择：{selectType}")
    match selectType:
        case ['2'] | ['3', '3-1'] | ['3', '3-2'] | ['3', '3-3'] | ['3', '3-4']:
            # 一般流程和四类
            if not credentials.is_oa_logged_in or not credentials.is_gld_logged_in:
                oa = login_oa(browser)
                gld = login_gld(browser)
                return combine_login_results(gld, oa)
        case ['1', '1-1']:
            # 手签章
            if not credentials.is_oa_logged_in:
                oa = login_oa()
                return oa


def get_gld_list(browser=None):
    return get_gld_lists(browser)


# 根据标题切换到对应网页
def switch_to_window_by_title(driver, target_title):
    """切换到第一个标题包含 target_title 的窗口，返回 True；找不到返回 False"""
    # 保存当前窗口句柄，以便后续可能需要恢复
    original_handle = driver.current_window_handle
    
    # 遍历所有窗口句柄
    for handle in driver.window_handles:
        # 先切换到当前遍历的窗口
        driver.switch_to.window(handle)
        # 检查窗口标题是否包含目标标题
        if target_title in driver.title:
            return True
    
    # 如果没有找到匹配的窗口，恢复到原始窗口
    driver.switch_to.window(original_handle)
    return False