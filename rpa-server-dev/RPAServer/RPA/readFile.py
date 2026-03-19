import os
import zipfile
from docx import Document
import tkinter as tk
from tkinter import messagebox
from RPAServer.RPA.rpa_config import current_directory
import requests
from RPAServer.RPA.rpa_config import API_KEY, SECRET_KEY
import base64
import urllib
import json
import re


# 解压zip
class extractFile:
    def __init__(self, master, base_folder, todo_folder, down_file_name):
        # 相对路径
        # config.current_directory = os.getcwd()
        # 需要解压文件路径
        self.file_path = f'{current_directory}\{base_folder}\{todo_folder}\{down_file_name}'
        # 解压文件路径
        self.extract_to = f'{current_directory}\{base_folder}\{todo_folder}'

        # print(config.current_directory)
        # print(f"{base_folder}\{todo_folder}\{down_file_name}")
        # self.file_path = f'{config.current_directory}\download\[C组团住宅区屋面工程专项施工方案][测试项目][JSFA-202502-8625][其他方案]测试\JSFA-202502-8625_20250417103948780.zip'
        # self.extract_to = f'{config.current_directory}\download\[C组团住宅区屋面工程专项施工方案][测试项目][JSFA-202502-8625][其他方案]测试'
        self.master = master
        self.master.attributes('-topmost', True)  # 设置窗口置顶
        self.status_label = tk.Label(master, text="")
        self.status_label.pack(pady=10)

    # 解压zip
    def extract_zip(self):
        """提取 ZIP 文件到指定目录，处理文件名编码问题"""

        if not os.path.exists(self.file_path):
            print(f"文件不存在: {self.file_path}")
            return

        if not os.path.exists(self.extract_to):
            os.makedirs(self.extract_to)

        self.status_label.config(text='文件解压中')
        self.master.update()  # 更新界面
        try:
            with zipfile.ZipFile(self.file_path, 'r') as zip_ref:
                for file_info in zip_ref.infolist():
                    original_filename = file_info.filename

                    # 尝试使用 GBK 解码文件名
                    try:
                        # 这里将文件名从 GBK 解码为 UTF-8
                        filename = original_filename.encode('cp437').decode('gbk')  # 先用 cp437 编码再用 gbk 解码
                    except Exception as e:
                        print(f"解码失败: {e}, 使用原始文件名")
                        filename = original_filename  # 如果解码失败，使用原始文件名

                    # 确保输出路径正确
                    output_path = os.path.join(self.extract_to, filename)
                    os.makedirs(os.path.dirname(output_path), exist_ok=True)

                    # 解压文件
                    try:
                        with zip_ref.open(original_filename) as source, open(output_path, 'wb') as target:
                            target.write(source.read())
                        print(f"成功解压文件: {filename}")
                    except Exception as e:
                        print(f"解压文件时出错: {e}")

            self.status_label.config(text='文件解压成功！！')
            self.master.quit()
            self.master.destroy()
            print(f"成功解压缩到: {self.extract_to}")
            return self.extract_to
        except zipfile.BadZipFile:
            print("错误：文件不是一个有效的 ZIP 文件")
            messagebox.showerror("错误", "文件不是一个有效的 ZIP 文件")
        except Exception as e:
            print(f"发生错误: {e}")
            messagebox.showerror("错误", f"发生错误: {e}")


KEYWORDS = re.compile(r'(?:方案|预案|验收表|验收确认表|验收表(续表)|续表|论证表|论证审查表|验收表（续表）)$')  # 以这三个词结尾即可
CODE_LINE = re.compile(r"^[A-Za-z0-9]+$")  # 纯编号行 （纯字母+数字）


class readFile:
    def __init__(self):
        self.file_name = ''
        self.file_list = []
        pass

    # 读取文件
    def get_access_token(self):
        # """
        # 使用 AK，SK 生成鉴权签名（Access Token）
        # :return: access_token，或是None(如果错误)
        # """
        url = "https://aip.baidubce.com/oauth/2.0/token"
        params = {"grant_type": "client_credentials", "client_id": API_KEY, "client_secret": SECRET_KEY}
        return str(requests.post(url, params=params).json().get("access_token"))

    def get_file_content_as_base64(self, path, urlencoded=False):
        # """
        # 获取文件base64编码
        # :param path: 文件路径
        # :param urlencoded: 是否对结果进行urlencoded
        # :return: base64编码信息
        # """
        with open(path, "rb") as f:
            content = base64.b64encode(f.read()).decode("utf8")
            if urlencoded:
                content = urllib.parse.quote_plus(content)
        return content

    def process_files(self, file_path, new_fm_path=None):
        # print(file_path)
        # """核心文件处理逻辑，只保留最新日期的方案、附图和意见类文件"""
        try:
            # 获取所有文件的完整路径（排除 ZIP 文件）
            all_file_paths = [
                os.path.join(file_path, file_name)
                for file_name in os.listdir(file_path)
                if not file_name.endswith('.zip')
            ]
            print(f"所有文件路径（排除 ZIP）: {all_file_paths}")

            # 一般流程，四类方案： 审批文件为按封面、方案、附图、意见处理表，其余归为附加文件（由用户输入）
            # 一般流程，四类方案： 如果用户上传了封面文件，则要替换成这里的封面文件

            # 清空file_list以便重新构建
            self.file_list = []
            
            # 创建已处理文件集合，用于避免重复处理
            processed_files = set()
            
            # 如果用户上传了封面文件，则使用上传的封面
            if new_fm_path:
                self.file_list.append(new_fm_path)
            else:
                # 添加所有封面文件
                cover_files = [
                    os.path.join(file_path, file_name)
                    for file_name in os.listdir(file_path)
                    if "封面" in file_name and not file_name.endswith('.zip')
                ]
                self.file_list.extend(cover_files)
                # 将封面文件添加到已处理集合中，避免重复处理
                for cover_file in cover_files:
                    processed_files.add(cover_file)
            
            # 定义文件类型和对应的关键词
            file_types = {
                "方案": ["方案"],  # 方案文件关键词
                "附图": ["附图"],
                "意见": ["意见回复表", "意见自查表", "意见表", "意见"]
            }
            
            # 使用集合跟踪已处理的文件，避免重复添加
            processed_files = set()
            
            # 处理每种类型的文件
            for file_type, keywords in file_types.items():
                # 收集该类型的所有文件
                files_with_date = []
                files_without_date = []
                
                for file_name in os.listdir(file_path):
                    # 跳过ZIP文件
                    if file_name.endswith('.zip'):
                        continue
                    
                    # 检查是否符合当前文件类型
                    if file_type == "方案":
                        # 方案文件需要包含"方案"但不包含"封面"
                        if "方案" in file_name and "封面" not in file_name:
                            full_path = os.path.join(file_path, file_name)
                            # 尝试提取日期
                            date_str = self.extract_date(file_name)
                            if date_str:
                                files_with_date.append((full_path, date_str, file_name))
                                # print(f"找到带日期的{file_type}类文件: {file_name}, 日期: {date_str}")
                            else:
                                files_without_date.append((full_path, file_name))
                                # print(f"找到无日期的{file_type}类文件: {file_name}")
                    else:
                        # 其他类型文件只需包含对应关键词，并且没有被处理过
                        full_path = os.path.join(file_path, file_name)
                        if any(keyword in file_name for keyword in keywords) and full_path not in processed_files:
                            # 尝试提取日期
                            date_str = self.extract_date(file_name)
                            if date_str:
                                files_with_date.append((full_path, date_str, file_name))
                                # print(f"找到带日期的{file_type}类文件: {file_name}, 日期: {date_str}")
                            else:
                                files_without_date.append((full_path, file_name))
                                # print(f"找到无日期的{file_type}类文件: {file_name}")
                
                # 处理有日期的文件
                if files_with_date:
                    # 按日期降序排序
                    files_with_date.sort(key=lambda x: x[1], reverse=True)
                    # 添加最新日期的文件
                    self.file_list.append(files_with_date[0][0])
                    # 记录已处理的文件
                    processed_files.add(files_with_date[0][0])
                    print(f"{file_type}类文件已筛选，保留最新日期文件: {files_with_date[0][2]}")
                
                # 对于所有类型的文件，同时添加所有不带日期的文件
                for file_path_no_date, file_name_no_date in files_without_date:
                    # 确保文件没有被处理过（避免重复）
                    if file_path_no_date not in processed_files:
                        self.file_list.append(file_path_no_date)
                        processed_files.add(file_path_no_date)
                        print(f"添加无日期的{file_type}类文件: {file_name_no_date}")
                
                # 如果既没有带日期的文件，也没有不带日期的文件
                if not files_with_date and not files_without_date:
                    print(f"没有找到{file_type}类文件")
            
            print(f"筛选后的文件列表: {self.file_list}")

            # 筛选包含“封面”的文件的名称
            cover_file_names = []
            if new_fm_path:
                cover_file_names = [new_fm_path]
            else:
                cover_file_names = [
                    file_name for file_name in os.listdir(file_path)
                    if "封面" in file_name and not file_name.endswith('.zip')
                ]
            # print(f"------------含封面：：：{cover_file_names}-------------")
            if not cover_file_names:
                print("未找到包含关键字 '封面' 的文件。")
                return

            for file_name in cover_file_names:
                self.file_name = file_name
                # print(f"文件名：{file_name}")

                # 检查文件扩展名是否符合文本、Word或PDF
                if file_name.endswith(('.txt', '.docx', '.pdf')):
                    file_path = os.path.join(file_path, file_name)
                    try:
                        if file_name.endswith('.txt'):
                            self.process_txt(file_path)
                        elif file_name.endswith('.docx'):
                            self.process_docx(file_path)
                        elif file_name.endswith('.pdf'):
                            # return self.process_pdf(file_path)
                            title_projectName = self.process_pdfs(file_path)
                            return (title_projectName[1], title_projectName[0], self.file_list)
                    except Exception as e:
                        print(f"读取文件 '{file_path}' 失败，错误信息：{e}")
        except FileNotFoundError:
            print(f"文件路径‘{file_path}’不存在，请检查路径是否正确。")
        except PermissionError:
            print(f"没有权限访问文件夹‘{file_path}’，请检查权限！")


    def process_file(self, file_path):
        # """处理用户指定的封面文件，并提取封面名称"""
        try:
            # 检查文件扩展名是否符合文本、Word或PDF
            if file_path.endswith(('.txt', '.docx', '.pdf')):
                try:
                    if file_path.endswith('.txt'):
                        self.process_txt(file_path)
                    elif file_path.endswith('.docx'):
                        self.process_docx(file_path)
                    elif file_path.endswith('.pdf'):
                        return self.process_pdfs(file_path)
                except Exception as e:
                    print(f"读取文件 '{file_path}' 失败，错误信息：{e}")
        except FileNotFoundError:
            print(f"文件路径‘{file_path}’不存在，请检查路径是否正确。")
        except PermissionError:
            print(f"没有权限访问文件夹‘{file_path}’，请检查权限！")


    def process_txt(self, file_path):
        """处理 TXT 文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
                print("TXT 文件内容如下：")
                print(content)
        except Exception as e:
            print(f"读取 TXT 文件失败，错误信息：{e}")

    def process_docx(self, file_path):
        """处理 Word 文件"""
        try:
            doc = Document(file_path)
            print("Word 文件内容如下：")
            for paragraph in doc.paragraphs:
                print(paragraph.text)
        except Exception as e:
            print(f"读取 Word 文件失败，错误信息：{e}")

    # 百度OCR：https://console.bce.baidu.com/support/?u=aiconsole&timestamp=1745803695093#/api?product=AI&project=%E6%96%87%E5%AD%97%E8%AF%86%E5%88%AB&parent=%E9%80%9A%E7%94%A8%E5%9C%BA%E6%99%AFOCR&api=rest%2F2.0%2Focr%2Fv1%2Fpdf_parse&method=post
    def process_pdf(self, file_path):
        url = "https://aip.baidubce.com/rest/2.0/ocr/v1/accurate_basic?access_token=" + self.get_access_token()
        payload = f'pdf_file={self.get_file_content_as_base64(file_path, True)}'
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json'
        }
        response = requests.request("POST", url, headers=headers, data=payload.encode("utf-8"))
        print(response.text)
        return self.extract_project_name_from_json(json.loads(response.text))
   

    # 识别封面文件pdf：逐页识别 + 有序去重
    def process_pdfs(self, file_path):
        url = "https://aip.baidubce.com/rest/2.0/ocr/v1/accurate_basic?access_token=" + self.get_access_token()
        base64_pdf = self.get_file_content_as_base64(file_path, True)   # 只读一次
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json'
        }
        response = requests.request("POST", url, headers=headers, data=f'pdf_file={base64_pdf}'.encode("utf-8"))
        print('response',response.text)
        projectName = self.extract_project_name_from_json(response.json())[0]
        total_page = response.json().get("pdf_file_size", 1)   # 总页数
        
        seen, title_list = set(), []
        title = self.pick_names(response.json())
        seen.add(title)
        title_list.append(title)
        if total_page > 1:
            for page in range(2, total_page + 1):
                payload = f'pdf_file={base64_pdf}&pdf_file_num={page}'
                response = requests.request("POST", url, headers=headers, data=payload.encode("utf-8"))
                print('response',response.text)
                if not projectName:
                    projectName = self.extract_project_name_from_json(response.json())[0]
                title = self.pick_names(response.json())
                if title and title not in seen:   # 去重且保留首次顺序
                    seen.add(title)
                    title_list.append(title)
        print('当前pdf的页数：', total_page)
        print(f'方案名称：{title_list}，工程名称：{projectName}')
        return (title_list, projectName)


    def pdf_Result(self, file_path):
        # 返回识别结果
        url = "https://aip.baidubce.com/rest/2.0/ocr/v1/accurate_basic?access_token=" + self.get_access_token()
        payload = f'pdf_file={self.get_file_content_as_base64(file_path, True)}'
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json'
        }
        response = requests.request("POST", url, headers=headers, data=payload.encode("utf-8"))
        print(response.text)
        return response.json()

    # 抽取OCR识别结果中的 文件名称 和 工程名称

    @staticmethod
    def pick_names(ocr_json: dict) -> str:
        words_result = ocr_json.get("words_result", [])
        if not words_result:
            return ""
        
        # 1. 处理续表情况
        for i in range(len(words_result) - 1):
            cur = words_result[i]["words"].strip()
            nxt = words_result[i + 1]["words"].strip()
            # 情况① 需要拼后再删
            if cur.endswith(("（", "（续")) and nxt in ("表)", "）"):
                merged_txt = cur + nxt
                words_result[i]["words"] = re.sub(r'[（(]续表[)）]', '', merged_txt) # 去掉不管是 (续表) 还是 （续表）
                words_result.pop(i + 1)          # 删掉被合并的那一行
                break

            # 情况② 本行已经完整出现（续表），直接删掉
            if cur.endswith(("（续表）", "(续表)")):
                words_result[i]["words"] = cur[:-4]
                break    

        # 2. 优先寻找包含"方案"、"预案"等关键词的行，这些通常包含真正的方案名称
        for item in words_result:
            txt = item["words"].strip()
            # 使用已定义的KEYWORDS正则表达式，确保关键词出现在行尾
            if KEYWORDS.search(txt):
                # 检查是否是纯编号行
                if not CODE_LINE.fullmatch(txt):
                    return txt
        
        # 3. 如果找不到包含关键词的行，尝试更宽松的匹配 - 查找包含"工程"的行
        for item in words_result:
            txt = item["words"].strip()
            if "工程" in txt and not CODE_LINE.fullmatch(txt):
                return txt
        
        # 4. 如果以上都找不到，且第一行是纯编号，尝试返回第二行
        if len(words_result) > 1:
            first_line = words_result[0]["words"].strip()
            second_line = words_result[1]["words"].strip()
            if CODE_LINE.fullmatch(first_line) and not CODE_LINE.fullmatch(second_line):
                return second_line
        
        # 5. 最后才回退到第一行
        return words_result[0]["words"].strip()

        # 2. 工程名
        # pat = re.compile(r"(?:工程名称|单位（子单位）工程名称|项目名称)[:：]\s*(.+?)(?:工程地点|工程地址|项目地点|$)")
        # prefix_re = re.compile(r"(?:工程名称|单位（子单位）工程名称|项目名称)[:：；]")
        # # 后缀正则（工程地点 / 工程地址 / 项目地址）
        # suffix_re = re.compile(r"(?:工程地点|工程地址|项目地址)[:：；]")

        # start_line = end_line = -1
        # for idx, item in enumerate(words_result):
        #     txt = item["words"].strip()
        #     if prefix_re.search(txt):
        #         start_line = idx
        #     if suffix_re.search(txt):
        #         end_line = idx
        #         break

        # project = ""
        # if start_line != -1:
        #     if end_line != -1 and start_line < end_line:
        #         # 跨行拼接：前缀行之后 到 后缀行之前
        #         project = "".join(
        #             item["words"].strip()
        #             for item in words_result[start_line + 1: end_line]
        #         )
        #     else:
        #         # 没有后缀，直接取前缀行里“：”后面的内容
        #         whole = words_result[start_line]["words"].strip()
        #         project = prefix_re.sub("", whole).strip()

        # # 去掉首尾多余符号
        # project = re.sub(r"^[：:\s,，、]+|[：:\s,，、]+$", "", project)
        # if not project:
        #     project = "项目名称没有识别成功"

        return subject

    def extract_project_name_from_json(self, json_data):
        try:
            # 获取 words_result 列表
            words_result = json_data.get("words_result", [])

            # 初始化捕获旗标和结果字符串
            project_name = ""
            capturing = False

            # 定义起始字段和停止字段列表
            start_keywords = ["GD-C1-325/1", "单位（子单位）工程名称：", "工程名称:", "GD-C1-326/1", "GD-C1-327/1", "工程名称"]
            stop_keywords = ["工程地点：", "工程地点；", "总承包施工单位：", "专业承包施工单位：", "总承包单位：",
                             "专业承(分)包单位(盖章)：", "地点", "验收节点", "施工总承包", "施工总承包单位"]

            for i, item in enumerate(words_result):
                words = item.get("words", "").strip()

                # 如果包含起始字段，进入捕获模式
                # 情况 1：本行同时出现起始关键字+冒号
                if any(key in words for key in ["工程名称", "单位（子单位）工程名称"]) and ("：" in words or ":" in words):
                    capturing = True
                    part = re.split(r'[:：]', words, 1)[-1].strip()
                    if part:                       # 冒号后面有内容 → 直接拿走
                        project_name += part + " "
                        break
                    # 冒号后面没内容 → 继续走“下一行”逻辑，不 break

                # 情况 2：起始关键字独占一行（无冒号 或 冒号后为空）→ 取下一行整行当名字
                if words.rstrip("：:") in {"工程名称", "单位（子单位）工程名称"} and i + 1 < len(words_result):
                    capturing = True
                    next_txt = words_result[i + 1]["words"].strip()
                    project_name += next_txt + " "
                    break
                
                # 如果正在捕获，将后续内容拼接
                if capturing:
                    # 检测停止条件，结束捕获
                    if any(stop in words for stop in stop_keywords):
                        break
                    project_name += words + " "
                    

            # 清理结果：去掉不必要的关键字
            # project_name = project_name.replace("单位（子单位）工程名称：", "").strip()

            # 移除结果中的所有多余空格（包括中间空格）
            # project_name = re.sub(r'\s+', '', project_name)
            project_name = re.sub(r'^(单位（子单位）工程名称|工程名称)[:：]?', '', project_name).strip()

            print("\n提取到的工程名称:", project_name)
            return (project_name, self.file_name.replace("封面.pdf", ""), self.file_list)
        except Exception as e:
            print(f"提取工程名称时发生错误: {e}")
            return None

    def extract_project_name(self, section_text):
        """从区间内容提取工程名称"""
        lines = section_text.splitlines()
        project_name = ""
        capture = False  # 标记是否开始捕获工程名称

        for i, line in enumerate(lines):
            if "工 程 名 称:" in line:
                capture = True
                current_line_content = line.split("工 程 名 称:")[1].strip()

                if i > 0:
                    # 拼接前一行
                    previous_line = lines[i - 1].strip()
                    if previous_line not in project_name:
                        project_name += previous_line + " "

                if current_line_content not in project_name:
                    project_name += current_line_content

                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    if next_line not in project_name:
                        project_name += " " + next_line
            elif capture:
                if any(keyword in line for keyword in ["总承包单位", "编制人", "审核人"]):
                    break
                if line.strip() not in project_name:
                    project_name += " " + line.strip()

        # 清理格式化结果
        project_name = " ".join(project_name.split())
        print("\n提取到的工程名称1111:", project_name)
        return project_name


    # 日期提取函数，支持8位和4位日期格式
    def extract_date(self, file_name):
        # 尝试匹配8位数字日期（如20240309），不使用单词边界，确保能在任何位置匹配
        date_pattern_8 = re.compile(r'(20\d{2}|19\d{2})\d{4}')
        match_8 = date_pattern_8.search(file_name)
        if match_8:
            return match_8.group()
        
        # 尝试匹配4位数字日期（如0309），同样不使用单词边界
        date_pattern_4 = re.compile(r'\d{4}')
        match_4 = date_pattern_4.search(file_name)
        if match_4:
            date_str = match_4.group()
            # 验证是否为合理的月日格式（1-12月，1-31日）
            if len(date_str) == 4:
                # 只对看起来像月日的数字进行验证
                month = int(date_str[:2])
                day = int(date_str[2:])
                if 1 <= month <= 12 and 1 <= day <= 31:
                    # 为4位日期添加当前年份前缀（简单处理）
                    return f"2024{date_str}"
        # 没有找到有效的日期
        return None