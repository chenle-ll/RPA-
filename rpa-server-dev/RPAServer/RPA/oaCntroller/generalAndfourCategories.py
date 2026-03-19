from RPAServer.RPA.rpa_config import (
    DriverManager,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException
import os


class GeneralAndfourCategories:
    def __init__(self, file_path, type, many, attachFile, namePhoneDepartment):
        self.file_path = file_path
        self.type = type
        self.many = many
        # 附加文件
        self.attachFile = attachFile
        self.name = namePhoneDepartment['name']
        self.phone = namePhoneDepartment['phone']
        self.department = namePhoneDepartment['department']

    def goIFrame(self, iframe_name, browser):
        driver = DriverManager.get_driver(browser)
        #  """切换到指定的 iframe"""
        try:
            iframe = driver.find_element(By.CSS_SELECTOR, iframe_name)
            driver.switch_to.frame(iframe)
        except Exception as e:
            print(f"切换到 iframe {iframe_name} 发生错误: {e}")

    def set_input_value(self, title, value, browser):
        driver = DriverManager.get_driver(browser)
        try:
            # 找到有目标文本的 <tr> 元素
            WebDriverWait(driver, 10).until(
                # //tr[td//pre[text()="主送单位"]]
                EC.presence_of_element_located((By.XPATH, "//tr[td//pre[text()='" + title + "']]//input"))
            ).send_keys(value)
        except TimeoutException:
            print(f"Timeout while waiting for element with title {title}")

    def set_textarea_value(self, title1, title2, value, browser):
        driver = DriverManager.get_driver(browser)
        print(value)
        try:
            # 找到有目标文本的 <tr> 元素
            tr_element = WebDriverWait(driver, 10).until(
                # //tr[td//pre[text()="主送单位"]]
                # EC.presence_of_element_located((By.XPATH, "//tr[contains(., '"+ title1 +"') and contains(., '"+ title2 +"')]//textarea[2]"))
                # EC.presence_of_element_located((By.XPATH, "//tr[contains(., '办理事由') and contains(., '(授权文件)')]//textarea[2]"))
                EC.visibility_of_element_located((By.XPATH,
                                                  "//tr[td//pre[contains(text(), '" + title1 + "') and contains(text(), '" + title2 + "')]]//textarea[1]"))
            )

            ### 对 textarea 元素输入文本
            tr_element.clear()  # 可能需要在输入前清空
            tr_element.send_keys(value)
            print("文本输入完成")
            return
        except TimeoutException:
            print(f"Timeout while waiting for element with title {title1}")

    # 上传文件
    def authorize(self, file_paths, index, browser):
        driver = DriverManager.get_driver(browser)
        self.goIFrame('#contentAndComment > iframe', browser)
        print(f"------------文件路径：：：{file_paths}-------------")
        print(f"------------index：：：{index}-------------")
        try:
            # 查找授权书父元素并查找图标
            xpath_expression = f"(//div[contains(@class, 'cap4-attach__cnt')])[{index}]"
            parent_div = WebDriverWait(driver, 10).until(
                # EC.presence_of_element_located((By.XPATH, f"//div[contains(@class, 'cap4-attach__cnt')]"))
                EC.presence_of_element_located((By.XPATH, xpath_expression))
            )

            # 查找并点击图标
            icon_element = parent_div.find_element(By.XPATH, ".//div[@class='icon CAP cap-icon-fujian']")
            icon_element.click()
            driver.switch_to.default_content()
            # 等待弹窗加载
            WebDriverWait(driver, 10).until(
                EC.visibility_of_element_located((By.CSS_SELECTOR, "#UploadPage_main"))
            )

            # 切换至 `iframe`
            driver.switch_to.frame(driver.find_element(By.CSS_SELECTOR, "#UploadPage_main > iframe"))

            # 检查文件元素并上传
            file_input = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, "file1"))
            )
            # file_path = os.path.abspath(file_paths)
            # if not os.path.exists(file_path):
            #     raise FileNotFoundError(f"文件路径不存在: {file_path}")

            # file_input.send_keys(file_path)

            # 准备用换行分隔的路径以上传多个文件
            file_paths_str = "\n".join([os.path.abspath(path) for path in file_paths])

            # 上传文件路径到输入框
            file_input.send_keys(file_paths_str)

            # 4. 点击弹窗中的“确定”按钮
            confirm_button = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable((By.ID, "b1"))  # 检查按钮 ID 或其他属性
            )
            confirm_button.click()
            print("文件上传成功")
            driver.switch_to.default_content()

        except Exception as e:
            print(f"发生异常: {e}")
            driver.execute_script("alert(f'发生异常: {e}');")

