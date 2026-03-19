from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
from selenium.webdriver.support import expected_conditions as EC
from RPAServer.RPA.rpa_config import DriverManager, inject_credentials, CredentialsConfig, ResponseBuilder


SOURCE_LOGIN_URL = "https://oa.gzmcg.com/seeyon/index.jsp"
# https://oa.gzmcg.com/seeyon/main.do?method=main 已登录
GLD_LOGIN_URL = "http://www.gzmcgsyb.com:8888/"



@inject_credentials
def login_oa(browser=None, credentials=None):
    # 使用force_new=False确保不强制创建新的浏览器实例
    driver = DriverManager.get_driver(browser, force_new=False)
    """
    登录OA系统，并监测导航栏元素是否出现。
    """
    if credentials.is_oa_logged_in:
        # 已登录
        return ResponseBuilder.success(message="OA已登录")
    else:
        try:
            username, password = credentials.get_oa_credentials()

            if not credentials.has_oa_web_tab:
                driver.execute_script("window.open()")
                # 获取新打开窗口的句柄（最后一个）
                oa_window_handle = driver.window_handles[-1]
                driver.switch_to.window(oa_window_handle)
                # 打开登录页面
                driver.get(SOURCE_LOGIN_URL)
            else:
                # 使用已经保存的OA窗口句柄
                oa_window_handle = DriverManager.get_system_window("oa")
                if oa_window_handle and oa_window_handle in driver.window_handles:
                    driver.switch_to.window(oa_window_handle)
                else:
                    # 如果没有保存或窗口已关闭，寻找OA标签页
                    original_handle = driver.current_window_handle
                    for handle in driver.window_handles:
                        driver.switch_to.window(handle)
                        if SOURCE_LOGIN_URL in driver.current_url:
                            oa_window_handle = handle
                            break
                    driver.switch_to.window(original_handle)

            # 记录已打开oa页面
            credentials.set_oa_web()

            # 填写用户名和密码
            email_input = driver.find_element(By.ID, "login_username")
            email_input.clear()
            email_input.send_keys(username)

            password_input = driver.find_element(By.ID, "login_password")
            password_input.clear()
            password_input.send_keys(password)

            # 点击登录按钮
            check_btn = driver.find_element(By.ID, 'login_button')
            check_btn.click()

            # 标志变量，用来跟踪状态
            login_error_detected = False
            nav_bar_detected = False

            wait = WebDriverWait(driver, 3)
            try:
                login_error_element = wait.until(
                    EC.visibility_of_element_located((By.ID, "login_error"))
                )
                style = login_error_element.get_attribute("style")
                if "display: block" in style:
                    error_message = login_error_element.text.strip()
                    login_error_detected = True
                    print(error_message)
                    # return ResponseBuilder.error(message="登录失败", reason = error_message)
            except Exception as e:
                print(f"OA未能监测到错误提示:{str(e)}")

            try:
                nav_bar_element = wait.until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, ".magnet-type-1 .item"))
                )
                nav_bar_detected = True
                print("OA监测到导航栏")
            except Exception as e:
                print(f"OA未能监测到导航栏{str(e)}")

            # 判断是否登录成功，登录成功返回成功，登录失败回到前端页面，并且设置登录状态为false
            if nav_bar_detected:
                credentials.set_oa_login_status(True)
                # 获取当前窗口句柄并保存
                oa_window_handle = driver.current_window_handle
                DriverManager.save_system_window("oa", oa_window_handle)
                DriverManager.start_monitoring("oa")
                return ResponseBuilder.success(message="OA登录成功！！！")
            else:
                # 切回原始窗口
                original_handle = driver.window_handles[0] if len(driver.window_handles) > 0 else None
                if original_handle:
                    driver.switch_to.window(original_handle)
                credentials.set_oa_login_status(False)

            if login_error_detected:
                return ResponseBuilder.error(message=f"OA登录失败:{error_message}", reason=error_message)
            elif nav_bar_detected:
                # oa系统登录状态
                return ResponseBuilder.success(message="OA登录成功！！！")
            else:
                # DriverManager.quit_driver()

                # oa系统登录状态

                return ResponseBuilder.error(message="未知错误", reason="未能确认是否登录成功或失败")
        except Exception as e:
            # DriverManager.quit_driver()
            # oa系统登录状态
            return ResponseBuilder.error(message="未知错误", reason=str(e))


@inject_credentials
def login_gld(browser=None, credentials=None):
    # 使用force_new=False确保不强制创建新的浏览器实例
    driver = DriverManager.get_driver(browser, force_new=False)
    if credentials.is_gld_logged_in:
        return ResponseBuilder.success(message="广联达已登录")
    else:
        try:
            if not credentials.has_gld_web_tab:
                driver.execute_script("window.open()")
                # 获取新打开窗口的句柄（最后一个）
                gld_window_handle = driver.window_handles[-1]
                driver.switch_to.window(gld_window_handle)
                driver.get(GLD_LOGIN_URL)
            else:
                # 使用已经保存的GLD窗口句柄
                gld_window_handle = DriverManager.get_system_window("gld")
                if gld_window_handle and gld_window_handle in driver.window_handles:
                    driver.switch_to.window(gld_window_handle)
                else:
                    # 如果没有保存或窗口已关闭，寻找GLD标签页
                    original_handle = driver.current_window_handle
                    for handle in driver.window_handles:
                        driver.switch_to.window(handle)
                        if GLD_LOGIN_URL in driver.current_url:
                            gld_window_handle = handle
                            break
                    driver.switch_to.window(original_handle)

            # 记录已打开gld页面
            credentials.set_gld_web()
            username, password = credentials.get_gld_credentials()

            # 搜索用户名并填写
            email_input = driver.find_element(By.ID, "username")
            email_input.clear()  # Clear field
            email_input.send_keys(username)  # Enter text

            # 搜索密码框并填写
            email_input_password = driver.find_element(By.ID, "password")
            email_input_password.clear()  # Clear field
            email_input_password.send_keys(password)  # Enter text

            # 点击登录按钮
            check_btn = driver.find_element(By.ID, 'btLogin')
            check_btn.click()

            # 标志变量，用来跟踪状态
            login_error_detected = False
            nav_bar_detected = False
            wait = WebDriverWait(driver, 3)
            try:
                login_error_element = wait.until(
                    EC.text_to_be_present_in_element((By.ID, "pmsg"), "未知的用户名或错误密码")
                )
                if login_error_element:
                    login_error_detected = True
                    # 广联达是否登录
                    credentials.set_gld_login_status(False)
                    print("未知的用户名或错误密码")
                    error_message = '未知的用户名或错误密码'

            except Exception as e:
                print(f"未能监测到错误提示{str(e)}")

            try:
                has_nav = wait.until(
                    EC.presence_of_element_located((By.XPATH, '//div[@class="l2_headtop_right_tabblk"]//li/span/a[text()="业务流程图导航"]'))
                )
                if has_nav:
                    nav_bar_detected = True
                    # 广联达是否登录
                    credentials.set_gld_login_status(True)
                    print("监测到导航")

            except Exception as e:
                print(f"未能监测到错误提示{str(e)}")

            if login_error_detected:
                # DriverManager.quit_driver()
                return ResponseBuilder.error(message=f"广联达登录失败:{error_message}", reason=error_message)
            elif nav_bar_detected:
                credentials.set_gld_login_status(True)
                # 获取当前窗口句柄并保存
                gld_window_handle = driver.current_window_handle
                DriverManager.save_system_window("gld", gld_window_handle)
                DriverManager.start_monitoring("gld")
                return ResponseBuilder.success(message="广联达登录成功！！！")

            else:
                # DriverManager.quit_driver()
                return ResponseBuilder.error(message="广联达未知错误", reason="未能确认是否登录成功或失败")


        except Exception as e:
            # DriverManager.quit_driver()
            return ResponseBuilder.error(message="广联达未知错误", reason=str(e))