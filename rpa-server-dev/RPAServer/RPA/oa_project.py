from RPAServer.RPA.index import switch_to_window_by_title
from RPAServer.RPA.rpa_config import (
    DriverManager,
    credentials, ResponseBuilder
)
from RPAServer.RPA.common import get_path
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.webdriver import ActionChains
import time
from RPAServer.RPA.readFile import readFile
from selenium.common.exceptions import TimeoutException
from RPAServer.RPA.oaCntroller.generalAndfourCategories import GeneralAndfourCategories
from RPAServer.RPA.login_oa_gld import login_oa


class OAFill:
    def __init__(self, file_path, type, many, attachFile, namePhoneDepartment, titleProject=None, approval_path=None, new_fm_path=None):
        # 一般流程、四类流程：解压文件路径； 手签章流程：封面文件路径
        self.file_path = file_path
        self.type = type
        self.many = many
        # 附加文件
        self.attachFile = attachFile
        self.name = namePhoneDepartment['name']
        self.phone = namePhoneDepartment['phone']
        self.department = namePhoneDepartment['department']
        # 如果 titleProject 不传，就使用默认值
        if titleProject is None:
            self.fileTitle = None
            self.fileProject = None
        else:
            self.fileTitle = titleProject[0]  # 用户上传的封面文件标题
            self.fileProject = titleProject[1]  # 用户上传的封面文件工程名称
        self.approval_path = approval_path  # 审批文件路径
        self.new_fm_path = new_fm_path      # 一般流程、四类流程的封面文件

    def _check_window_exists(self, driver, wait_time=60, check_interval=2):
        """检查窗口是否存在的公共方法"""
        for _ in range(wait_time // check_interval):
            try:
                # 尝试获取当前窗口句柄，检查窗口是否存在
                current_handle = driver.current_window_handle
                if current_handle not in driver.window_handles:
                    # 窗口已关闭，立即切换回主界面
                    print("检测到表单窗口已关闭")
                    switch_to_window_by_title(driver, 'RPA操作界面')
                    return False
            except Exception:
                # 如果获取窗口句柄失败，说明窗口可能已关闭
                print("无法获取表单窗口信息，可能已关闭")
                switch_to_window_by_title(driver, 'RPA操作界面')
                return False
            time.sleep(check_interval)
        return True

    def oa_new_open_item(self, browser):
        driver = DriverManager.get_driver(browser)
        # driver.switch_to.window(driver.window_handles[1])
        switch_to_window_by_title(driver, '广州市建筑协同管理软件')
        # 检查登录
        if not credentials.has_oa_web_tab or not credentials.is_oa_logged_in:
            oa_login = login_oa(browser)
            return oa_login
        else:
            oa = GeneralAndfourCategories(self.file_path, self.type, self.many, self.attachFile,
                                          {'name': self.name, 'phone': self.phone, 'department': self.department})

            wait = WebDriverWait(driver, 20)
            try:
                new_item = wait.until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, '.magnet-type-1 .item'))
                )
                new_item.click()
            except Exception as e:
                print(e)

            window_handles = driver.window_handles
            driver.switch_to.window(window_handles[-1])

            # refresh2_a
            go_new_model = driver.find_element(By.ID, 'refresh2_a')
            go_new_model.click()

            try:
                iframe_dialog = wait.until(
                    EC.visibility_of_element_located((By.ID, '_main'))
                )
                oa.goIFrame('#_main > iframe', browser=browser)
                # 搜索框填入
                # search_input = driver.find_element(By.CSS_SELECTOR, "#templateName")

                # 点击搜索
                driver.find_element(By.CSS_SELECTOR, ".search_btn").click()

                # ['3', '3-1']
                print(f'类型：{self.type}')
                match self.type:
                    case ['2'] | ['3', '3-1'] | ['3', '3-2'] | ['3', '3-3'] | ['3', '3-4']:
                        # search_input.send_keys('使用股份公司印章签批单')
                        # 查找对应模板
                        driver.find_element(By.XPATH, value='/html/body/ul/li[2]/input').send_keys('使用股份公司印章签批单')
                        # 接下来点击搜索
                        driver.find_element(By.XPATH, value='/html/body/ul/li[4]/a').click()
                        span = wait.until(
                            EC.element_to_be_clickable(
                                (By.XPATH, "//span[contains(text(), '使用股份公司印章签批单')]")
                            )
                        )
                        span.click()
                        # 返回主文档
                        driver.switch_to.default_content()
                        # 查找确认并且点击
                        driver.find_element(By.XPATH, "//a[@onclick='dialogWinBtnClick1(event,this)']").click()
                        driver.find_element(By.ID, 'contentAndComment')
                        time.sleep(1)
                        oa.goIFrame('#contentAndComment > iframe', browser=browser)

                        # 读取文件
                        read_file = readFile()
                        file_text = read_file.process_files(self.file_path, self.new_fm_path)
                        if not file_text:
                            switch_to_window_by_title(driver, 'RPA操作界面')
                            return ResponseBuilder.error(message="未能正确识别到文书标题和工程名称，请检查该方案对应的封面文件")
                        # print(f"-------{file_text}-------")
                        # print(file_text[0])
                        # print(file_text[1])
                        # 项目名称==文件名称去掉封面  file_text[1]
                        # 方案名称==工程名称 file_text[0]
                        title_str = '，'.join(file_text[1])
                        oa.set_input_value("文书标题", f'{title_str}（{file_text[0]}）', browser=browser)

                        # =============写入oa模板=============
                        oa.set_input_value("主送单位", file_text[0], browser=browser)

                        # =============写入份数=============
                        oa.set_input_value("用章份数", self.many, browser=browser)

                        # =============办理事由=============
                        if self.type == ['2']:
                            reason = f"{file_text[0]}现处于施工阶段， {title_str}已经审批，现需申请股份公章盖章事宜。经核查，此方案不属于授权书备注范围内。"
                        elif self.type == ['3', '3-1']:
                            reason = f"{file_text[0]}现处于施工阶段， {title_str}已经审批，现需申请股份公章盖章事宜。经核查，此方案属于授权书备注范围内第一类。"
                        elif self.type == ['3', '3-2']:
                            reason = f"{file_text[0]}现处于施工阶段， {title_str}已经审批，现需申请股份公章盖章事宜。经核查，此方案属于授权书备注范围内第二类。"
                        elif self.type == ['3', '3-3']:
                            reason = f"{file_text[0]}现处于施工阶段， {title_str}已经审批，现需申请股份公章盖章事宜。经核查，此方案属于授权书备注范围内第三类。"
                        elif self.type == ['3', '3-4']:
                            reason = f"{file_text[0]}现处于施工阶段， {title_str}已经审批，现需申请股份公章盖章事宜。经核查，此方案属于授权书备注范围内第四类。"

                        oa.set_textarea_value("办理事由", "(授权文件)", reason, browser)

                        # =============勾选股份公司、股份合同=============
                        driver.find_element(By.XPATH,
                                            "//td[contains(., '股份公司、股份合同')]//div[@class='cap4-checkbox__icon']").click()

                        # =============经办人=============
                        driver.find_element(By.CSS_SELECTOR, '.cap4-people__showTetxZspan').click()
                        try:
                            send_person = wait.until(
                                EC.presence_of_element_located((By.CSS_SELECTOR, '.cap4-people__input'))
                            )
                            send_person.send_keys(self.name)
                            person_list = wait.until(
                                EC.visibility_of_all_elements_located((By.CSS_SELECTOR, '.cap4-choose__item'))
                            )
                            if person_list:
                                person_list[0].click()
                        except Exception as e:
                            print(f"没找到经办人：{str(e)}")
                        time.sleep(0.5)

                        # =============手机号=============
                        try:
                            my_phone = WebDriverWait(driver, 10).until(
                                EC.presence_of_element_located(
                                    (By.XPATH, "//td[contains(., '手机号码：')]/following-sibling::td//input"))
                            )
                            my_phone.clear()
                            my_phone.send_keys(self.phone)
                        except TimeoutException:
                            print(f"手机号搜索超时")

                        # =============选部门=============
                        driver.find_element(By.CSS_SELECTOR, '.icon.CAP.cap-icon-xuanbumen').click()
                        driver.switch_to.default_content()
                        # SelectPeopleDialog_main
                        try:
                            wait.until(
                                EC.visibility_of_element_located((By.CSS_SELECTOR, "#SelectPeopleDialog_main"))
                            )
                            oa.goIFrame('#SelectPeopleDialog_main > iframe', browser=browser)
                        except Exception as e:
                            print(f"未找到部门列表")

                        driver.find_element(By.LINK_TEXT, self.department).click()
                        driver.find_element(By.CSS_SELECTOR, '.select_selected').click()
                        driver.switch_to.default_content()
                        # 确定按钮
                        driver.find_element(By.CSS_SELECTOR,
                                            '.layui-layer-btn.layui-layer-btn- > .common_button_emphasize').click()

                        # =============授权书=============
                        authorization_path = get_path('authorization_path')
                        oa.authorize([rf"{authorization_path}"], 1, browser=browser)
                        # self.authorize([r"E:\PythonProject\2024-2025股份技术负责人授权书（内部版）.pdf"],1)

                        # =============用章审批材料=============
                        # file_paths_list = ast.literal_eval(file_text[3])
                        # print(file_paths_list)
                        # self.authorize([r"E:\PythonProject\2024-2025股份技术负责人授权书（内部版）.pdf"],2)
                        print(file_text[2])
                        material = []
                        change_attach_list = []
                        if self.attachFile:
                            material.extend(self.attachFile.split(','))
                        material.extend(file_text[2])
                        #     attach_list = self.attachFile.split(",")
                        #     for item in attach_list:
                        #         change_attach_list.append(rf"{item}")
                        # material.extend(change_attach_list)
                        oa.authorize(material, 2, browser=browser)
                        # 添加窗口存在性检查的等待
                        if not self._check_window_exists(driver):
                            return ResponseBuilder.error(message="表单窗口已关闭，请重新开始流程")
                    case ['1', '1-1']:
                        # 查找对应模板
                        driver.find_element(By.XPATH, "//span[contains(text(), '使用印章签批单（工程事业部）V2.0')]").click()
                        # 返回主文档
                        driver.switch_to.default_content()
                        # 查找确认并且点击
                        driver.find_element(By.XPATH, "//a[@onclick='dialogWinBtnClick1(event,this)']").click()
                        driver.find_element(By.ID, 'contentAndComment')
                        time.sleep(1)
                        oa.goIFrame('#contentAndComment > iframe', browser=browser)

                        # =============文书标题=============
                        title_str = '，'.join(self.fileTitle)
                        driver.find_element(By.XPATH, '/html/body/div/section/div[3]/div/section/div[3]/table/tr[2]/td[3]/div/div/section/div[2]/div/textarea[1]').send_keys(f'{title_str}（{self.fileProject}）')
                        
                        # =============主送单位=============
                        driver.find_element(By.XPATH,'/html/body/div/section/div[3]/div/section/div[3]/table/tr[3]/td[3]/div/div/section/div[2]/div/textarea[1]').send_keys(self.fileProject)
                         
                        # =============部门=============
                        driver.find_element(By.CSS_SELECTOR, '.icon.CAP.cap-icon-xuanbumen').click()
                        driver.switch_to.default_content()
                        try:
                            wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "#SelectPeopleDialog_main")))
                            oa.goIFrame('#SelectPeopleDialog_main > iframe', browser=browser)
                            driver.find_element(By.LINK_TEXT, self.department).click()
                            driver.find_element(By.CSS_SELECTOR, '.select_selected').click()
                            driver.switch_to.default_content()
                            # 确定按钮
                            driver.find_element(By.CSS_SELECTOR,
                                            '.layui-layer-btn.layui-layer-btn- > .common_button_emphasize').click()
                            # 等待页面加载完成，返回到表单iframe
                            wait.until(EC.frame_to_be_available_and_switch_to_it((By.ID, 'zwIframe')))
                        except Exception as e:
                            print(f"未找到部门")
                            driver.switch_to.default_content()
                            driver.find_element(By.XPATH, '/html/body/div[10]/span[2]/a').click()  # 关闭
                            # 等待页面加载完成，返回到表单iframe
                            wait.until(EC.frame_to_be_available_and_switch_to_it((By.ID, 'zwIframe')))
                        
                        # =============写入份数=============
                        driver.find_element(By.XPATH, '/html/body/div/section/div[3]/div/section/div[3]/table/tr[7]/td[5]/div/div/section/div[2]/div/input').send_keys(self.many)
                        
                        # =============勾选总工手签章=============
                        driver.find_element(By.XPATH, '//td[contains(., "总工手签章")]//div[@class="cap4-checkbox__icon"]').click()
                        
                        # =============备注=============
                        driver.find_element(By.CSS_SELECTOR,
                                            value='#field0050_id > section > div.cap4-text__right.field-content-wrapper > div > input[type=text]').send_keys(
                            '方案已经审批，现申请手签章，请领导批阅。')
                        
                        # =============手机号=============
                        driver.find_element(By.XPATH,'/html/body/div/section/div[3]/div/section/div[4]/table/tr[7]/td[4]/div/div/section/div[2]/div/input').send_keys(self.phone)
                        
                        # =============经办人=============
                        driver.find_element(By.CSS_SELECTOR, '#field0051_id > section > div.cap4-people__right.field-content-wrapper > div > div.cap4-people__picker > div').click()
                        # time.sleep(2)
                        driver.switch_to.default_content()
                        peopleIframe = wait.until(EC.presence_of_element_located(
                            (By.CSS_SELECTOR, "#SelectPeopleDialog_main > iframe")
                        ))
                        driver.switch_to.frame(peopleIframe)
                        try:
                            driver.find_element(By.CSS_SELECTOR, '#q').send_keys(self.name)  # 输入框
                            driver.find_element(By.ID, 'seachGroup').click()  # 勾选集团复选框
                            driver.find_element(By.CSS_SELECTOR, '#common_search_ul > li:nth-child(2) > a > em').click()
                            # time.sleep(1)
                            options = wait.until(
                                EC.presence_of_all_elements_located((By.CSS_SELECTOR, '#memberDataBody option'))
                            )
                            # ActionChains(driver).double_click(person_element).perform()  # 双击选中该option元素
                            # wait.until(EC.element_to_be_clickable((By.XPATH, '/html/body/table/tbody/tr/td/table/tbody/tr[2]/td/table/tbody/tr/td[3]/div/select/option'))).click()
                            # driver.switch_to.default_content()
                            # confirm_btn = wait.until(
                            #     EC.element_to_be_clickable(
                            #         (By.CSS_SELECTOR,
                            #          '.layui-layer-btn0.margin_r_10.common_button.common_button_emphasize'))
                            # )
                            # confirm_btn.click()  # 点击确认
                            for opt in options:
                                text = opt.text
                                if self.name in text:
                                    ActionChains(driver).double_click(opt).perform()
                                    driver.switch_to.default_content()
                                    # 等待确认按钮可点击
                                    confirm_btn = wait.until(
                                        EC.element_to_be_clickable(
                                            (By.CSS_SELECTOR,
                                             '.layui-layer-btn0.margin_r_10.common_button.common_button_emphasize'))
                                    )
                                    confirm_btn.click()
                                    break
                            else:
                                raise TimeoutException("未找到含关键字的 option")
                        except Exception as e:
                            print(f"没找到经办人：{str(e)}")
                        
                        # =============上传用章文件（封面材料）=============
                        oa.authorize([rf"{self.file_path}"], 1, browser=browser)
                        
                        # =============上传审批文件（任务处理意见表）=============
                        oa.authorize(self.approval_path, 2, browser=browser)
                        # 添加窗口存在性检查的等待
                        if not self._check_window_exists(driver):
                            return ResponseBuilder.error(message="表单窗口已关闭，请重新开始流程")
                    case ['1', '1-2']:
                        # 查找对应模板
                        # driver.find_element(By.XPATH, "//span[contains(text(), '使用印章签批单（工程事业部）V2.0')]").click()
                        driver.find_element(By.XPATH, value='/html/body/ul/li[2]/input').send_keys('使用印章签批单')
                        # 接下来点击搜索
                        driver.find_element(By.XPATH, value='/html/body/ul/li[4]/a').click()
                        span = wait.until(
                            EC.element_to_be_clickable(
                                (By.XPATH, "//span[contains(text(), '使用印章签批单（工程事业部）V2.0')]")
                            )
                        )
                        span.click()
                        # 返回主文档
                        driver.switch_to.default_content()
                        # 查找确认并且点击
                        driver.find_element(By.XPATH, "//a[@onclick='dialogWinBtnClick1(event,this)']").click()
                        driver.find_element(By.ID, 'contentAndComment')
                        time.sleep(1)
                        # 进入表单填写数据-----------------------------------------------------------
                        oa.goIFrame('#contentAndComment > iframe', browser=browser)
                        # 填写文书标题-----------------------------------
                        title_str = '，'.join(self.fileTitle)
                        driver.find_element(By.XPATH,
                                            '/html/body/div/section/div[3]/div/section/div[3]/table/tr[2]/td[3]/div/div/section/div[2]/div/textarea[1]').send_keys(
                            f'{title_str}（{self.fileProject}）')
                        # 填写主送单位
                        driver.find_element(By.XPATH,
                                            '/html/body/div/section/div[3]/div/section/div[3]/table/tr[3]/td[3]/div/div/section/div[2]/div/textarea[1]').send_keys(
                            self.fileProject)
                        # 填写办事事由-----------------------------------#
                        driver.find_element(By.CSS_SELECTOR,
                                            value='#field0050_id > section > div.cap4-text__right.field-content-wrapper > div > input[type=text]').send_keys(
                            '技术材料现申请手签章，请领导审批！')
                        # 填写用章名称 -----------------------------------
                        driver.find_element(By.XPATH,
                                            value='//*[@id="field0067_id"]/section/div[1]/div/div/div').click()
                        # =============部门=============
                        driver.find_element(By.CSS_SELECTOR, '.icon.CAP.cap-icon-xuanbumen').click()
                        driver.switch_to.default_content()
                        try:
                            wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "#SelectPeopleDialog_main")))
                            oa.goIFrame('#SelectPeopleDialog_main > iframe', browser=browser)
                            driver.find_element(By.LINK_TEXT, self.department).click()
                            driver.find_element(By.CSS_SELECTOR, '.select_selected').click()
                            driver.switch_to.default_content()
                            # 确定按钮
                            driver.find_element(By.CSS_SELECTOR,
                                                '.layui-layer-btn.layui-layer-btn- > .common_button_emphasize').click()
                            # 等待页面加载完成，返回到表单iframe
                            wait.until(EC.frame_to_be_available_and_switch_to_it((By.ID, 'zwIframe')))
                        except Exception as e:
                            print(f"未找到部门")
                            driver.switch_to.default_content()
                            driver.find_element(By.XPATH, '/html/body/div[10]/span[2]/a').click()  # 关闭
                            # 等待页面加载完成，返回到表单iframe
                            wait.until(EC.frame_to_be_available_and_switch_to_it((By.ID, 'zwIframe')))
                        # # 填写手机号码--------------------------------
                        driver.find_element(By.XPATH,
                                            value='/html/body/div/section/div[3]/div/section/div[4]/table/tr[7]/td[4]/div/div/section/div[2]/div/input').send_keys(
                            self.phone)
                        # 填写用章份数-----------------------------------
                        driver.find_element(By.XPATH,
                                            value='/html/body/div/section/div[3]/div/section/div[3]/table/tr[7]/td[5]/div/div/section/div[2]/div/input').send_keys(
                            self.many)
                        # 填写经办人------------------------------------
                        driver.find_element(By.CSS_SELECTOR,
                                            '#field0051_id > section > div.cap4-people__right.field-content-wrapper > div > div.cap4-people__picker > div').click()
                        # time.sleep(2)
                        # 打开了人员弹窗
                        driver.switch_to.default_content()
                        peopleIframe = wait.until(EC.presence_of_element_located(
                            (By.CSS_SELECTOR, "#SelectPeopleDialog_main > iframe")
                        ))
                        driver.switch_to.frame(peopleIframe)
                        try:
                            # 搜索框输入
                            driver.find_element(By.CSS_SELECTOR, '#q').send_keys(self.name)
                            # 勾选全集团seachGroup
                            driver.find_element(By.ID, 'seachGroup').click()
                            # 单击检索
                            driver.find_element(By.CSS_SELECTOR, '#common_search_ul > li:nth-child(2) > a > em').click()
                            options = wait.until(
                                EC.presence_of_all_elements_located((By.CSS_SELECTOR, '#memberDataBody option'))
                            )
                            for opt in options:
                                text = opt.text  # 显示文本
                                value = opt.get_attribute("value")  # value 属性
                                title = opt.get_attribute("title")  # title 属性
                                acc_id = opt.get_attribute("accountid")  # 自定义 accountid
                                # print(text, value, title, acc_id)
                                # 4. 根据关键字点击
                                if self.name in text:
                                    ActionChains(driver).double_click(opt).perform()
                                    driver.switch_to.default_content()
                                    # 等待确认按钮可点击
                                    confirm_btn = wait.until(
                                        EC.element_to_be_clickable(
                                            (By.CSS_SELECTOR,
                                             '.layui-layer-btn0.margin_r_10.common_button.common_button_emphasize'))
                                    )
                                    confirm_btn.click()
                                    break
                            else:
                                raise TimeoutException("未找到含关键字的 option")
                        except Exception as e:
                            print(f"没找到经办人：{str(e)}")
                        
                        # 上传用章审批材料附件（封面材料） ------------------
                        oa.authorize([rf"{self.file_path}"], 1, browser=browser)
                        # 添加窗口存在性检查的等待
                        if not self._check_window_exists(driver):
                            return ResponseBuilder.error(message="表单窗口已关闭，请重新开始流程")

                # 表单填写完毕，提示
                try:
                    switch_to_window_by_title(driver, 'RPA操作界面')
                    return ResponseBuilder.success(message="当前流程已走完，可重新选择封面文件发起新流程。")
                except Exception as e:
                    print(f"切换回主界面失败: {str(e)}")
                    # 发生异常时也需要关闭跳过检测模式
                    DriverManager.set_skip_detection(False)
                    return ResponseBuilder.error(message="当前流程已完成，但返回主界面失败")
            except Exception as e:
                error_msg = str(e)
                print(f"检测输入框失败:{error_msg}")
                # 发生异常时也需要关闭跳过检测模式
                DriverManager.set_skip_detection(False)
                # 检查是否是窗口已关闭的错误
                if "no such window" in error_msg or "target window already closed" in error_msg:
                    try:
                        # 尝试切换回主界面
                        if len(driver.window_handles) > 0:
                            driver.switch_to.window(driver.window_handles[0])
                        switch_to_window_by_title(driver, 'RPA操作界面')
                        return ResponseBuilder.success(message="表单窗口已关闭，请重新开始流程")
                    except:
                        return ResponseBuilder.error(message="表单窗口已关闭，系统无法自动恢复")
                else:
                    try:
                        switch_to_window_by_title(driver, 'RPA操作界面')
                    except:
                        pass
                    return ResponseBuilder.error(message="当前流程出错")
