from selenium import webdriver
import os
from selenium.webdriver.chrome.options import Options
import json
import atexit
import psutil
import logging
import subprocess
import re
import tempfile
import threading
# 不使用webdriver_manager
# from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 相对路径
current_directory = os.getcwd()

# # 初始化日志
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
current_directory = os.getcwd()

# 百度OCR
# 地址：https://console.bce.baidu.com/support/?u=aiconsole&timestamp=1745803695093#/api?product=AI&project=%E6%96%87%E5%AD%97%E8%AF%86%E5%88%AB&parent=%E9%80%9A%E7%94%A8%E5%9C%BA%E6%99%AFOCR&api=rest%2F2.0%2Focr%2Fv1%2Faccurate_basic&method=post
API_KEY = "7vYGG457Jsi9mgPLN3HYx5Jv"
SECRET_KEY = "DryhjP9TChQ79rJBskzQNYY9alQogEYw"
FILE_PATH_TXT = "config.txt"  # 保存授权书路径的文件

# 用户选择的一般流程，四类，手签章
global_selected_type = ''

# global_folder_path = 'download\[地基与基础分部工程专项施工方案][测试项目][JSFA-202502-8619][其他方案]测试'

# 登录信息
class CredentialsConfig:
    def __init__(self, oa_username: str = None, oa_password: str = None, gld_username: str = None, gld_password: str = None):
        self.oa_username = oa_username
        self.oa_password = oa_password
        self.gld_username = gld_username
        self.gld_password = gld_password
        self.is_oa_logged_in = False
        self.is_gld_logged_in = False
        self.has_oa_web_tab = False
        self.has_gld_web_tab = False


    def set_credentials(self, oa_username: str, oa_password: str, gld_username: str, gld_password: str):
        """设置登录信息"""
        self.oa_username = oa_username
        self.oa_password = oa_password
        self.gld_username = gld_username
        self.gld_password = gld_password
    # oa
    def get_oa_credentials(self):
        """获取登录信息"""
        return self.oa_username, self.oa_password

    # 广联达
    def get_gld_credentials(self):
        return self.gld_username, self.gld_password

    # 广联达是否登录
    def set_gld_login_status(self, status):
        self.is_gld_logged_in = status

    # oa是否登录
    def set_oa_login_status(self, status):
        self.is_oa_logged_in = status

    def set_oa_web(self):
        self.has_oa_web_tab = True

    def set_gld_web(self):
        self.has_gld_web_tab = True


# 实例化配置（全局）
credentials = CredentialsConfig()

# 装饰器：动态传递登录信息
def inject_credentials(func):
    """为函数注入登录信息"""
    def wrapper(*args, **kwargs):
        # 自动配置用户名和密码
        kwargs['credentials'] = credentials
        return func(*args, **kwargs)
    return wrapper


# 返回参数
class ResponseBuilder:
    """用于构造统一的响应结果"""
    @staticmethod
    def success(message: str = "操作成功", data: dict = None, code=200):
        """构造成功结果"""
        return {
            "code": code,
            "message": message,
            "data": data,
        }

    @staticmethod
    def error(message: str = "操作失败", reason: str = None, code=500):
        """构造失败结果"""
        return {
            "code": code,
            "message": message,
            "data": reason,
        }


# 确保drivers目录存在
drivers_dir = os.path.join(current_directory, 'drivers')
if not os.path.exists(drivers_dir):
    os.makedirs(drivers_dir)
    print(f"创建drivers目录: {drivers_dir}")

# 检查Chrome浏览器是否安装
def is_chrome_installed():
    """检查系统中是否安装了Chrome浏览器"""
    try:
        # Windows系统下Chrome的默认安装路径
        chrome_paths = [
            os.path.join(os.environ.get('PROGRAMFILES', 'C:\\Program Files'), 'Google', 'Chrome', 'Application', 'chrome.exe'),
            os.path.join(os.environ.get('PROGRAMFILES(X86)', 'C:\\Program Files (x86)'), 'Google', 'Chrome', 'Application', 'chrome.exe'),
            os.path.join(os.environ.get('LOCALAPPDATA', os.path.join('C:\\Users', os.environ.get('USERNAME', ''),'AppData', 'Local')), 'Google', 'Chrome', 'Application', 'chrome.exe')
        ]

        for path in chrome_paths:
            if os.path.exists(path):
                print(f"找到Chrome浏览器: {path}")
                return True, path

        print("未找到Chrome浏览器，请确保已安装Chrome")
        return False, None
    except Exception as e:
        print(f"检查Chrome安装时出错: {str(e)}")
        return False, None

# 获取Chrome浏览器版本
def get_chrome_version(chrome_path):
    """获取Chrome浏览器的版本号"""
    try:
        import subprocess
        import re

        # 使用wmic命令获取Chrome版本信息
        # cmd = f'wmic datafile where name="{chrome_path.replace("\\", "\\\\")}" get Version /value'
        escaped_path = chrome_path.replace("\\", "\\\\")
        cmd = f'wmic datafile where name="{escaped_path}" get Version /value'
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True)
        output, error = process.communicate()
        output = output.decode('utf-8', errors='ignore')

        # 使用正则表达式提取版本号
        version_match = re.search(r'Version=([\d\.]+)', output)
        if version_match:
            version = version_match.group(1)
            print(f"Chrome浏览器版本: {version}")
            return version

        # 如果wmic命令失败，尝试使用PowerShell命令
        cmd = f'powershell -command "(Get-Item \"{chrome_path}\").VersionInfo.FileVersion"'
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True)
        output, error = process.communicate()
        output = output.decode('utf-8', errors='ignore').strip()

        if output and re.match(r'[\d\.]+', output):
            print(f"Chrome浏览器版本: {output}")
            return output

        print("无法获取Chrome浏览器版本")
        return None
    except Exception as e:
        print(f"获取Chrome浏览器版本失败: {str(e)}")
        return None

# 获取360浏览器内核版本
def get_360_browser_kernel_version(browser_path):
    """获取360浏览器的Chromium内核版本号"""
    try:
        import subprocess
        import re
        import tempfile
        import os
        import time

        # 方法1: 尝试从安装目录中的特定文件获取内核版本
        browser_dir = os.path.dirname(browser_path)
        # 360浏览器可能在安装目录下有版本信息文件
        version_files = [
            os.path.join(browser_dir, 'version'),
            os.path.join(browser_dir, 'version.ini'),
            os.path.join(browser_dir, 'chrome_version'),
            os.path.join(os.path.dirname(browser_dir), 'version'),
            os.path.join(os.path.dirname(browser_dir), 'chrome_version'),
        ]
        
        for v_file in version_files:
            if os.path.exists(v_file):
                try:
                    with open(v_file, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        # 查找类似Chrome/132.0.6834.83的字符串
                        kernel_match = re.search(r'Chrome/(\d+\.\d+\.\d+\.\d+)', content)
                        if kernel_match:
                            kernel_version = kernel_match.group(1)
                            print(f"从版本文件读取360浏览器内核版本: {kernel_version}")
                            return kernel_version
                        # 查找纯数字版本号
                        kernel_match = re.search(r'(\d+\.\d+\.\d+\.\d+)', content)
                        if kernel_match:
                            kernel_version = kernel_match.group(1)
                            print(f"从版本文件读取360浏览器内核版本: {kernel_version}")
                            return kernel_version
                except Exception:
                    continue
        
        # 方法2: 尝试通过注册表获取内核版本
        try:
            # 检查360安全浏览器注册表
            cmd = r'reg query "HKEY_CURRENT_USER\Software\360se6\Browser" /v Version'  
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True)
            output, error = process.communicate()
            output = output.decode('utf-8', errors='ignore')
            
            # 查找版本号
            version_match = re.search(r'\s+Version\s+REG_SZ\s+([\d\.]+)', output)
            if version_match:
                reg_version = version_match.group(1)
                print(f"从注册表读取360浏览器版本: {reg_version}")
                
                # 对于360浏览器，可能需要特殊处理版本映射
                # 16.x 系列可能对应Chromium 132.x
                # 这里我们使用一个简单的映射规则
                major_version = reg_version.split('.')[0]
                if major_version == '16':
                    # 如果是16.x版本，假设内核是132.x
                    print(f"检测到360浏览器16.x版本，假设内核版本为132.x")
                    return "132.0.6834.83"  # 用户提供的实际内核版本
        except Exception:
            pass
        
        # 方法3: 启动一个临时浏览器实例获取内核版本
        print("尝试通过启动临时浏览器实例获取内核版本...")
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            
            temp_profile_dir = tempfile.mkdtemp(suffix='_360_profile')
            
            options = Options()
            options.binary_location = browser_path
            options.add_argument(f'--user-data-dir={temp_profile_dir}')
            options.add_argument('--headless')  # 无头模式，不显示浏览器窗口
            options.add_argument('--disable-gpu')
            options.add_argument('--no-sandbox')
            options.add_argument('--log-level=3')
            
            # 使用与360浏览器配套的驱动
            driver_path = None
            # 查找360浏览器驱动
            possible_driver_paths = [
                # 浏览器安装目录
                os.path.join(os.path.dirname(browser_path), 'chromedriver.exe'),
                # 浏览器上层目录的drivers文件夹
                os.path.join(os.path.dirname(os.path.dirname(browser_path)), 'drivers', '360', 'chromedriver.exe'),
                # 当前脚本所在目录的drivers文件夹
                os.path.join(os.path.dirname(__file__), 'drivers', '360', 'chromedriver.exe'),
                os.path.join(os.path.dirname(__file__), 'drivers', 'chromedriver_360.exe'),
                # 打包后的dist目录
                os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'dist', 'drivers', 'chromedriver_360.exe'),
            ]
            
            for path in possible_driver_paths:
                if os.path.exists(path):
                    driver_path = path
                    break
            
            if not driver_path:
                # 如果找不到专用驱动，使用Chrome驱动
                chrome_driver_path = os.path.join(os.path.dirname(__file__), 'drivers', 'chromedriver.exe')
                if os.path.exists(chrome_driver_path):
                    driver_path = chrome_driver_path
                    print(f"使用Chrome驱动作为备选: {driver_path}")
                else:
                    print("警告: 未找到可用的驱动程序，无法通过浏览器实例获取内核版本")
                    # 不返回None，继续执行到方法4使用默认版本
            
            if driver_path:
                driver = webdriver.Chrome(executable_path=driver_path, options=options)
                
                # 访问Chrome版本信息页面
                driver.get('chrome://version/')
                time.sleep(2)  # 等待页面加载
                
                # 获取页面内容
                page_source = driver.page_source
                
                # 提取内核版本
                kernel_match = re.search(r'Google Chrome\s+(\d+\.\d+\.\d+\.\d+)', page_source)
                if kernel_match:
                    kernel_version = kernel_match.group(1)
                    print(f"通过浏览器实例获取360浏览器内核版本: {kernel_version}")
                    driver.quit()
                    # 清理临时目录
                    import shutil
                    shutil.rmtree(temp_profile_dir, ignore_errors=True)
                    return kernel_version
                
                driver.quit()
                # 清理临时目录
                import shutil
                shutil.rmtree(temp_profile_dir, ignore_errors=True)
        except Exception as e:
            print(f"通过浏览器实例获取内核版本失败: {str(e)}")
        
        # 方法4: 返回一个默认的内核版本（用户提供的已知版本）
        print(f"无法自动获取内核版本，使用用户提供的已知内核版本: 132.0.6834.83")
        return "132.0.6834.83"
    except Exception as e:
        print(f"获取360浏览器内核版本失败: {str(e)}")
        # 即使出现异常，也返回默认的内核版本
        return "132.0.6834.83"


# 获取驱动版本
def get_driver_version(driver_path):
    """获取WebDriver的版本号"""
    try:
        # 使用--version参数获取驱动版本
        cmd = f'{driver_path} --version'
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True)
        output, error = process.communicate()
        output = output.decode('utf-8', errors='ignore').strip()
        
        # 提取版本号 - 适配ChromeDriver的输出格式 (ChromeDriver 140.0.7339.186)
        version_match = re.search(r'ChromeDriver (\d+\.\d+\.\d+\.\d+)', output)
        if version_match:
            version = version_match.group(1)
            print(f"驱动版本: {version}")
            return version
        
        # 如果上述匹配失败，尝试更广泛的匹配，但优先获取完整版本号
        version_match = re.search(r'(\d+\.\d+\.\d+\.\d+)', output)
        if version_match:
            version = version_match.group(1)
            print(f"驱动版本(通过替代模式匹配): {version}")
            return version
            
        print(f"无法获取驱动版本，输出: {output}")
        return None
    except Exception as e:
        print(f"获取驱动版本失败: {str(e)}")
        return None

# 检查浏览器和驱动版本是否匹配
def check_browser_version_match(browser_version, driver_version):
    """检查浏览器和驱动版本是否匹配"""
    try:
        if not browser_version or not driver_version:
            return False
            
        # 提取主版本号
        browser_major = browser_version.split('.')[0]
        driver_major = driver_version.split('.')[0]
        
        # 主版本号相同视为匹配
        return browser_major == driver_major
    except Exception as e:
        print(f"版本比较出错: {str(e)}")
        return False

# 为了保持向后兼容性，保留原来的函数名
check_chrome_version_match = check_browser_version_match

# 获取Edge浏览器是否安装
def is_edge_installed():
    """检查系统中是否安装了Edge浏览器"""
    try:
        # Windows系统下Edge的默认安装路径
        edge_paths = [
            os.path.join(os.environ.get('PROGRAMFILES', r'C:\\Program Files'), 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
            # 添加32位程序目录的路径
            os.path.join(os.environ.get('PROGRAMFILES(X86)', r'C:\\Program Files (x86)'), 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
            os.path.join(os.environ.get('LOCALAPPDATA', os.path.join(r'C:\\Users', os.environ.get('USERNAME', ''),'AppData', 'Local')), 'Microsoft', 'Edge', 'Application', 'msedge.exe')
        ]

        for path in edge_paths:
            if os.path.exists(path):
                print(f"找到Edge浏览器: {path}")
                return True, path

        print("未找到Edge浏览器，请确保已安装Edge")
        return False, None
    except Exception as e:
        print(f"检查Edge安装时出错: {str(e)}")
        return False, None

# 获取Edge浏览器版本
def get_edge_version(edge_path):
    """获取Edge浏览器的版本号"""
    try:
        import subprocess
        import re
        # 使用wmic命令获取Edge版本信息
        escaped_path = edge_path.replace("\\", "\\\\")
        cmd = f'wmic datafile where name="{escaped_path}" get Version /value'
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True)
        output, error = process.communicate()
        output = output.decode('utf-8', errors='ignore')

        # 使用正则表达式提取版本号
        version_match = re.search(r'Version=([\d\.]+)', output)
        if version_match:
            version = version_match.group(1)
            print(f"Edge浏览器版本: {version}")
            return version

        # 如果wmic命令失败，尝试使用PowerShell命令
        cmd = f'powershell -command "(Get-Item \"{edge_path}\").VersionInfo.FileVersion"'
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=True)
        output, error = process.communicate()
        output = output.decode('utf-8', errors='ignore').strip()

        if output and re.match(r'[\d\.]+', output):
            print(f"Edge浏览器版本: {output}")
            return output

        print("无法获取Edge浏览器版本")
        return None
    except Exception as e:
        print(f"获取Edge浏览器版本失败: {str(e)}")
        return None

# 下载EdgeDriver
def download_msedgedriver(edge_version=None):
    """根据Edge版本下载匹配的EdgeDriver"""
    try:
        import requests
        import zipfile
        import io
        import re
        import shutil

        # 确保drivers目录存在
        drivers_dir = os.path.join(current_directory, 'drivers')
        if not os.path.exists(drivers_dir):
            os.makedirs(drivers_dir)
            print(f"创建drivers目录: {drivers_dir}")

        driver_path = os.path.join(drivers_dir, 'msedgedriver.exe')

        # 如果没有提供Edge版本，尝试使用最新版本
        if not edge_version:
            print("未提供Edge版本，尝试下载最新版本的EdgeDriver")
            # 获取最新版本的EdgeDriver
            try:
                # 获取最新版本号列表
                response = requests.get('https://msedgedriver.azureedge.net/LATEST_STABLE')
                if response.status_code == 200:
                    latest_version = response.text.strip()
                    print(f"最新的稳定版EdgeDriver版本: {latest_version}")
                    edge_version = latest_version
                else:
                    print(f"获取最新EdgeDriver版本信息失败，状态码: {response.status_code}")
                    return False, None
            except Exception as e:
                print(f"获取最新EdgeDriver版本失败: {str(e)}")
                return False, None
        else:
            print(f"使用提供的Edge版本: {edge_version}")

        # 构建下载链接：https://msedgedriver.microsoft.com/141.0.3537.38/edgedriver_win64.zip
        download_url = f'https://msedgedriver.microsoft.com/{edge_version}/edgedriver_win64.zip'
        print(f"下载EdgeDriver: {download_url}")
        
        try:
            import time
            print("正在发送下载请求...")
            start_time = time.time()
            
            # 添加更精细的超时设置和重试机制
            max_retries = 3
            retry_count = 0
            response = None
            
            while retry_count < max_retries:
                try:
                    # 分离连接超时和读取超时，优化网络性能
                    response = requests.get(download_url, stream=True, timeout=(10, 60))
                    if response.status_code == 200:
                        break
                except (requests.Timeout, requests.ConnectionError) as e:
                    retry_count += 1
                    if retry_count < max_retries:
                        print(f"下载尝试 {retry_count} 失败: {str(e)}，{2**retry_count}秒后重试...", flush=True)
                        time.sleep(2**retry_count)  # 指数退避
                    else:
                        raise
            
            end_time = time.time()
            print(f"下载请求完成，耗时: {end_time - start_time:.2f}秒")      
            # 优化内容长度获取方式，避免一次性加载大文件到内存
            content_length = int(response.headers.get('content-length', 0))
            print(f"响应内容长度: {content_length} 字节")
            
            if response.status_code == 200:
                # 使用分块下载代替一次性加载整个文件到内存
                try:
                    print("开始分块下载EdgeDriver...", flush=True)
                    
                    # 创建一个临时字节流来存储下载的内容
                    zip_data = io.BytesIO()
                    chunk_size = 8192  # 8KB chunks
                    downloaded_size = 0
                    
                    # 显示下载进度
                    for chunk in response.iter_content(chunk_size=chunk_size):
                        if chunk:
                            zip_data.write(chunk)
                            downloaded_size += len(chunk)
                            # 显示进度信息
                            if content_length > 0:
                                progress = (downloaded_size / content_length) * 100
                                print(f"下载进度: {downloaded_size}/{content_length} 字节 ({progress:.1f}%)", flush=True)
                            else:
                                print(f"已下载: {downloaded_size} 字节", flush=True)
                    
                    print("下载完成，正在处理ZIP文件...", flush=True)
                    
                    # 重置字节流位置到开始
                    zip_data.seek(0)
                    
                    # 处理下载的ZIP文件
                    print("正在创建ZIP文件对象...", flush=True)
                    with zipfile.ZipFile(zip_data) as zip_file:
                        print("ZIP文件对象创建成功")
                        # 检查ZIP文件内的结构
                        zip_contents = zip_file.namelist()
                        print(f"ZIP文件内容: {zip_contents}")
                        
                        # 查找msedgedriver.exe文件
                        msedgedriver_in_zip = None
                        for item in zip_contents:
                            print(f"检查ZIP项: {item}")
                            if item.endswith('msedgedriver.exe'):
                                msedgedriver_in_zip = item
                                print(f"找到msedgedriver.exe: {msedgedriver_in_zip}")
                                break
                        
                        if msedgedriver_in_zip:
                            # 创建临时目录来解压文件
                            import tempfile
                            print("正在创建临时目录...")
                            with tempfile.TemporaryDirectory() as temp_dir:
                                print(f"临时目录创建成功: {temp_dir}")
                                # 解压所有文件到临时目录
                                print("正在解压文件...")
                                zip_file.extractall(temp_dir)
                                print("文件解压成功")
                                
                                # 构建临时驱动路径
                                temp_driver_path = os.path.join(temp_dir, msedgedriver_in_zip)
                                print(f"临时驱动路径: {temp_driver_path}")
                                print(f"临时驱动文件是否存在: {os.path.exists(temp_driver_path)}")
                                
                                # 检查目标驱动路径的目录是否存在
                                driver_dir = os.path.dirname(driver_path)
                                if not os.path.exists(driver_dir):
                                    print(f"创建驱动目录: {driver_dir}")
                                    os.makedirs(driver_dir)
                                
                                # 复制驱动文件到目标位置
                                print(f"正在复制驱动文件到: {driver_path}")
                                shutil.copy2(temp_driver_path, driver_path)
                                print(f"驱动文件复制成功")
                                print(f"EdgeDriver下载并解压成功: {driver_path}")
                                print(f"最终驱动文件是否存在: {os.path.exists(driver_path)}")
                                return True, driver_path
                        else:
                            print(f"在ZIP文件中未找到msedgedriver.exe")
                            return False, None
                except zipfile.BadZipFile:
                    print("错误: 下载的文件不是有效的ZIP文件")
                    # 尝试保存响应内容到临时文件进行调试
                    try:
                        debug_file = os.path.join(os.path.dirname(driver_path), 'debug_download.bin')
                        with open(debug_file, 'wb') as f:
                            f.write(response.content)
                        print(f"已将下载内容保存到调试文件: {debug_file}")
                    except Exception as e:
                        print(f"保存调试文件失败: {str(e)}")
                    return False, None
                except PermissionError:
                    print("错误: 没有足够的权限执行文件操作")
                    return False, None
                except FileNotFoundError:
                    print("错误: 文件路径不存在")
                    return False, None
                except Exception as e:
                    print(f"处理ZIP文件时发生未知错误: {str(e)}")
                    # 打印异常的详细信息，包括堆栈跟踪
                    import traceback
                    print(f"异常详细信息: {traceback.format_exc()}")
                    return False, None
            else:
                print(f"下载EdgeDriver失败，状态码: {response.status_code}")
                print(f"请手动从以下链接下载: {download_url}")
                return False, None
        except requests.Timeout:
            print("错误: 下载请求超时")
            print(f"请手动从以下链接下载: {download_url}")
            return False, None
        except requests.ConnectionError:
            print("错误: 网络连接错误")
            print(f"请手动从以下链接下载: {download_url}")
            return False, None
        except requests.RequestException as e:
            print(f"错误: HTTP请求异常: {str(e)}")
            print(f"请手动从以下链接下载: {download_url}")
            return False, None
        except Exception as e:
            print(f"下载或解压EdgeDriver失败: {str(e)}")
            # 打印异常的详细信息，包括堆栈跟踪
            import traceback
            print(f"异常详细信息: {traceback.format_exc()}")
            print(f"请手动从以下链接下载: {download_url}")
            return False, None
    except Exception as e:
        print(f"下载EdgeDriver过程中发生错误: {str(e)}")
        return False, None

# 下载ChromeDriver (用于360浏览器)
def download_chromedriver_360(chrome_version=None):
    """根据Chrome版本下载匹配的ChromeDriver，并命名为chromedriver_360.exe"""
    try:
        import requests
        import zipfile
        import io
        import re
        import shutil

        # 确保drivers目录存在
        drivers_dir = os.path.join(current_directory, 'drivers')
        if not os.path.exists(drivers_dir):
            os.makedirs(drivers_dir)
            print(f"创建drivers目录: {drivers_dir}")

        driver_path = os.path.join(drivers_dir, 'chromedriver_360.exe')

        # 如果没有提供Chrome版本，尝试使用最新版本
        if not chrome_version:
            print("未提供Chrome版本，尝试下载最新版本的ChromeDriver")
            # 获取最新版本的ChromeDriver
            try:
                # 获取最新版本号列表
                response = requests.get('https://googlechromelabs.github.io/chrome-for-testing/last-known-good-versions-with-downloads.json')
                if response.status_code == 200:
                    data = response.json()
                    # 获取稳定版的ChromeDriver版本
                    if 'channels' in data and 'Stable' in data['channels']:
                        latest_version = data['channels']['Stable']['version']
                        print(f"最新的稳定版ChromeDriver版本: {latest_version}")
                        chrome_version = latest_version
                    else:
                        print("无法从JSON数据中获取最新版本")
                        return False, None
                else:
                    print(f"获取最新ChromeDriver版本信息失败，状态码: {response.status_code}")
                    return False, None
            except Exception as e:
                print(f"获取最新ChromeDriver版本失败: {str(e)}")
                return False, None
        else:
            print(f"使用提供的Chrome版本: {chrome_version}")

        # 使用新的下载链接格式
        # https://storage.googleapis.com/chrome-for-testing-public/142.0.7432.0/win64/chromedriver-win64.zip
        download_url = f'https://storage.googleapis.com/chrome-for-testing-public/{chrome_version}/win64/chromedriver-win64.zip'
        print(f"下载ChromeDriver(360浏览器用): {download_url}")
        
        try:
            import time
            print("正在发送下载请求...")
            start_time = time.time()
            
            # 添加更精细的超时设置和重试机制
            max_retries = 3
            retry_count = 0
            response = None
            
            while retry_count < max_retries:
                try:
                    # 分离连接超时和读取超时，优化网络性能
                    response = requests.get(download_url, stream=True, timeout=(10, 60))
                    if response.status_code == 200:
                        break
                except (requests.Timeout, requests.ConnectionError) as e:
                    retry_count += 1
                    if retry_count < max_retries:
                        print(f"下载尝试 {retry_count} 失败: {str(e)}，{2**retry_count}秒后重试...", flush=True)
                        time.sleep(2**retry_count)  # 指数退避
                    else:
                        raise
            
            end_time = time.time()
            print(f"下载请求完成，耗时: {end_time - start_time:.2f}秒")      
            # 优化内容长度获取方式，避免一次性加载大文件到内存
            content_length = int(response.headers.get('content-length', 0))
            print(f"响应内容长度: {content_length} 字节")
            
            if response.status_code == 200:
                # 使用分块下载代替一次性加载整个文件到内存
                try:
                    print("开始分块下载ChromeDriver...", flush=True)
                    
                    # 创建一个临时字节流来存储下载的内容
                    zip_data = io.BytesIO()
                    chunk_size = 8192  # 8KB chunks
                    downloaded_size = 0
                    
                    # 显示下载进度
                    for chunk in response.iter_content(chunk_size=chunk_size):
                        if chunk:
                            zip_data.write(chunk)
                            downloaded_size += len(chunk)
                            # 显示进度信息
                            if content_length > 0:
                                progress = (downloaded_size / content_length) * 100
                                print(f"下载进度: {downloaded_size}/{content_length} 字节 ({progress:.1f}%)", flush=True)
                            else:
                                print(f"已下载: {downloaded_size} 字节", flush=True)
                    
                    print("下载完成，正在处理ZIP文件...", flush=True)
                    
                    # 重置字节流位置到开始
                    zip_data.seek(0)
                    
                    # 处理下载的ZIP文件
                    print("正在创建ZIP文件对象...", flush=True)
                    with zipfile.ZipFile(zip_data) as zip_file:
                        print("ZIP文件对象创建成功")
                        # 检查ZIP文件内的结构
                        zip_contents = zip_file.namelist()
                        print(f"ZIP文件内容: {zip_contents}")
                        
                        # 查找chromedriver.exe文件
                        chromedriver_in_zip = None
                        for item in zip_contents:
                            print(f"检查ZIP项: {item}")
                            if item.endswith('chromedriver.exe'):
                                chromedriver_in_zip = item
                                print(f"找到chromedriver.exe: {chromedriver_in_zip}")
                                break
                        
                        if chromedriver_in_zip:
                            # 创建临时目录来解压文件
                            import tempfile
                            print("正在创建临时目录...")
                            with tempfile.TemporaryDirectory() as temp_dir:
                                print(f"临时目录创建成功: {temp_dir}")
                                # 解压所有文件到临时目录
                                print("正在解压文件...")
                                zip_file.extractall(temp_dir)
                                print("文件解压成功")
                                
                                # 构建临时驱动路径
                                temp_driver_path = os.path.join(temp_dir, chromedriver_in_zip)
                                print(f"临时驱动路径: {temp_driver_path}")
                                print(f"临时驱动文件是否存在: {os.path.exists(temp_driver_path)}")
                                
                                # 检查目标驱动路径的目录是否存在
                                driver_dir = os.path.dirname(driver_path)
                                if not os.path.exists(driver_dir):
                                    print(f"创建驱动目录: {driver_dir}")
                                    os.makedirs(driver_dir)
                                
                                # 复制驱动文件到目标位置（并重命名为chromedriver_360.exe）
                                print(f"正在复制驱动文件到: {driver_path}")
                                shutil.copy2(temp_driver_path, driver_path)
                                print(f"驱动文件复制成功")
                                print(f"ChromeDriver(360浏览器用)下载并解压成功: {driver_path}")
                                print(f"最终驱动文件是否存在: {os.path.exists(driver_path)}")
                                return True, driver_path
                        else:
                            print(f"在ZIP文件中未找到chromedriver.exe")
                            return False, None
                except zipfile.BadZipFile:
                    print("错误: 下载的文件不是有效的ZIP文件")
                    # 尝试保存响应内容到临时文件进行调试
                    try:
                        debug_file = os.path.join(os.path.dirname(driver_path), 'debug_download.bin')
                        with open(debug_file, 'wb') as f:
                            f.write(response.content)
                        print(f"已将下载内容保存到调试文件: {debug_file}")
                    except Exception as e:
                        print(f"保存调试文件失败: {str(e)}")
                    return False, None
                except PermissionError:
                    print("错误: 没有足够的权限执行文件操作")
                    return False, None
                except FileNotFoundError:
                    print("错误: 文件路径不存在")
                    return False, None
                except Exception as e:
                    print(f"处理ZIP文件时发生未知错误: {str(e)}")
                    # 打印异常的详细信息，包括堆栈跟踪
                    import traceback
                    print(f"异常详细信息: {traceback.format_exc()}")
                    return False, None
            else:
                print(f"下载ChromeDriver失败，状态码: {response.status_code}")
                print(f"请手动从以下链接下载: {download_url}")
                return False, None
        except requests.Timeout:
            print("错误: 下载请求超时")
            print(f"请手动从以下链接下载: {download_url}")
            return False, None
        except requests.ConnectionError:
            print("错误: 网络连接错误")
            print(f"请手动从以下链接下载: {download_url}")
            return False, None
        except requests.RequestException as e:
            print(f"错误: HTTP请求异常: {str(e)}")
            print(f"请手动从以下链接下载: {download_url}")
            return False, None
        except Exception as e:
            print(f"下载或解压ChromeDriver失败: {str(e)}")
            # 打印异常的详细信息，包括堆栈跟踪
            import traceback
            print(f"异常详细信息: {traceback.format_exc()}")
            print(f"请手动从以下链接下载: {download_url}")
            return False, None
    except Exception as e:
        print(f"下载ChromeDriver过程中发生错误: {str(e)}")
        return False, None


# 下载ChromeDriver (原始版本，保持向后兼容)
def download_chromedriver(chrome_version=None):
    """根据Chrome版本下载匹配的ChromeDriver"""
    try:
        import requests
        import zipfile
        import io
        import re
        import shutil

        # 确保drivers目录存在
        drivers_dir = os.path.join(current_directory, 'drivers')
        if not os.path.exists(drivers_dir):
            os.makedirs(drivers_dir)
            print(f"创建drivers目录: {drivers_dir}")

        driver_path = os.path.join(drivers_dir, 'chromedriver.exe')

        # 如果没有提供Chrome版本，尝试使用最新版本
        if not chrome_version:
            print("未提供Chrome版本，尝试下载最新版本的ChromeDriver")
            # 获取最新版本的ChromeDriver
            try:
                # 获取最新版本号列表
                response = requests.get('https://googlechromelabs.github.io/chrome-for-testing/last-known-good-versions-with-downloads.json')
                if response.status_code == 200:
                    data = response.json()
                    # 获取稳定版的ChromeDriver版本
                    if 'channels' in data and 'Stable' in data['channels']:
                        latest_version = data['channels']['Stable']['version']
                        print(f"最新的稳定版ChromeDriver版本: {latest_version}")
                        chrome_version = latest_version
                    else:
                        print("无法从JSON数据中获取最新版本")
                        return False, None
                else:
                    print(f"获取最新ChromeDriver版本信息失败，状态码: {response.status_code}")
                    return False, None
            except Exception as e:
                print(f"获取最新ChromeDriver版本失败: {str(e)}")
                return False, None
        else:
            print(f"使用提供的Chrome版本: {chrome_version}")

        # 使用新的下载链接格式
        # https://storage.googleapis.com/chrome-for-testing-public/142.0.7432.0/win64/chromedriver-win64.zip
        download_url = f'https://storage.googleapis.com/chrome-for-testing-public/{chrome_version}/win64/chromedriver-win64.zip'
        print(f"下载ChromeDriver: {download_url}")
        
        try:
            import time
            print("正在发送下载请求...")
            start_time = time.time()
            
            # 添加更精细的超时设置和重试机制
            max_retries = 3
            retry_count = 0
            response = None
            
            while retry_count < max_retries:
                try:
                    # 分离连接超时和读取超时，优化网络性能
                    response = requests.get(download_url, stream=True, timeout=(10, 60))
                    if response.status_code == 200:
                        break
                except (requests.Timeout, requests.ConnectionError) as e:
                    retry_count += 1
                    if retry_count < max_retries:
                        print(f"下载尝试 {retry_count} 失败: {str(e)}，{2**retry_count}秒后重试...", flush=True)
                        time.sleep(2**retry_count)  # 指数退避
                    else:
                        raise
            
            end_time = time.time()
            print(f"下载请求完成，耗时: {end_time - start_time:.2f}秒")      
            # 优化内容长度获取方式，避免一次性加载大文件到内存
            content_length = int(response.headers.get('content-length', 0))
            print(f"响应内容长度: {content_length} 字节")
            
            if response.status_code == 200:
                # 使用分块下载代替一次性加载整个文件到内存
                try:
                    print("开始分块下载ChromeDriver...", flush=True)
                    
                    # 创建一个临时字节流来存储下载的内容
                    zip_data = io.BytesIO()
                    chunk_size = 8192  # 8KB chunks
                    downloaded_size = 0
                    
                    # 显示下载进度
                    for chunk in response.iter_content(chunk_size=chunk_size):
                        if chunk:
                            zip_data.write(chunk)
                            downloaded_size += len(chunk)
                            # 显示进度信息
                            if content_length > 0:
                                progress = (downloaded_size / content_length) * 100
                                print(f"下载进度: {downloaded_size}/{content_length} 字节 ({progress:.1f}%)", flush=True)
                            else:
                                print(f"已下载: {downloaded_size} 字节", flush=True)
                    
                    print("下载完成，正在处理ZIP文件...", flush=True)
                    
                    # 重置字节流位置到开始
                    zip_data.seek(0)
                    
                    # 处理下载的ZIP文件
                    print("正在创建ZIP文件对象...", flush=True)
                    with zipfile.ZipFile(zip_data) as zip_file:
                        print("ZIP文件对象创建成功")
                        # 检查ZIP文件内的结构
                        zip_contents = zip_file.namelist()
                        print(f"ZIP文件内容: {zip_contents}")
                        
                        # 查找chromedriver.exe文件
                        chromedriver_in_zip = None
                        for item in zip_contents:
                            print(f"检查ZIP项: {item}")
                            if item.endswith('chromedriver.exe'):
                                chromedriver_in_zip = item
                                print(f"找到chromedriver.exe: {chromedriver_in_zip}")
                                break
                        
                        if chromedriver_in_zip:
                            # 创建临时目录来解压文件
                            import tempfile
                            print("正在创建临时目录...")
                            with tempfile.TemporaryDirectory() as temp_dir:
                                print(f"临时目录创建成功: {temp_dir}")
                                # 解压所有文件到临时目录
                                print("正在解压文件...")
                                zip_file.extractall(temp_dir)
                                print("文件解压成功")
                                
                                # 构建临时驱动路径
                                temp_driver_path = os.path.join(temp_dir, chromedriver_in_zip)
                                print(f"临时驱动路径: {temp_driver_path}")
                                print(f"临时驱动文件是否存在: {os.path.exists(temp_driver_path)}")
                                
                                # 检查目标驱动路径的目录是否存在
                                driver_dir = os.path.dirname(driver_path)
                                if not os.path.exists(driver_dir):
                                    print(f"创建驱动目录: {driver_dir}")
                                    os.makedirs(driver_dir)
                                
                                # 复制驱动文件到目标位置
                                print(f"正在复制驱动文件到: {driver_path}")
                                shutil.copy2(temp_driver_path, driver_path)
                                print(f"驱动文件复制成功")
                                print(f"ChromeDriver下载并解压成功: {driver_path}")
                                print(f"最终驱动文件是否存在: {os.path.exists(driver_path)}")
                                return True, driver_path
                        else:
                            print(f"在ZIP文件中未找到chromedriver.exe")
                            return False, None
                except zipfile.BadZipFile:
                    print("错误: 下载的文件不是有效的ZIP文件")
                    # 尝试保存响应内容到临时文件进行调试
                    try:
                        debug_file = os.path.join(os.path.dirname(driver_path), 'debug_download.bin')
                        with open(debug_file, 'wb') as f:
                            f.write(response.content)
                        print(f"已将下载内容保存到调试文件: {debug_file}")
                    except Exception as e:
                        print(f"保存调试文件失败: {str(e)}")
                    return False, None
                except PermissionError:
                    print("错误: 没有足够的权限执行文件操作")
                    return False, None
                except FileNotFoundError:
                    print("错误: 文件路径不存在")
                    return False, None
                except Exception as e:
                    print(f"处理ZIP文件时发生未知错误: {str(e)}")
                    # 打印异常的详细信息，包括堆栈跟踪
                    import traceback
                    print(f"异常详细信息: {traceback.format_exc()}")
                    return False, None
            else:
                print(f"下载失败，状态码: {response.status_code}")
                print(f"响应内容: {response.text[:100]}...")  # 只打印前100个字符
                print(f"请手动从以下链接下载: {download_url}")
                return False, None
        except Exception as e:
            print(f"下载ChromeDriver过程中发生错误: {str(e)}")
            return False, None
    except Exception as e:
        print(f"下载ChromeDriver过程中发生错误: {str(e)}")
        return False, None


# 检查并准备chromedriver
def check_and_prepare_chromedriver(chrome_path=None):
    """检查drivers目录中是否有chromedriver.exe，如果没有，尝试从其他位置复制或下载"""
    print("检查chromedriver.exe...")
    # 确保drivers目录存在
    drivers_dir = os.path.join(current_directory, 'drivers')
    if not os.path.exists(drivers_dir):
        os.makedirs(drivers_dir)
        print(f"创建drivers目录: {drivers_dir}")

    # 检查drivers目录中是否有chromedriver.exe
    driver_path = os.path.join(drivers_dir, 'chromedriver.exe')
    if os.path.exists(driver_path):
        print(f"找到chromedriver.exe: {driver_path}")
        return True, driver_path

    # 可能的chromedriver.exe位置
    possible_paths = [
        os.path.join(current_directory, 'chromedriver.exe'),  # 当前目录
        os.path.join(os.path.dirname(current_directory), 'drivers', 'chromedriver.exe'),  # 上级目录的drivers
        os.path.join('e:\\', 'chromedriver.exe'),  # E盘根目录
    ]

    # 检查每个可能的路径
    for path in possible_paths:
        if os.path.exists(path):
            print(f"在其他位置找到chromedriver.exe: {path}")
            try:
                # 复制到drivers目录
                import shutil
                shutil.copy2(path, driver_path)
                print(f"已将chromedriver.exe复制到drivers目录: {driver_path}")
                return True, driver_path
            except Exception as e:
                print(f"复制chromedriver.exe失败: {str(e)}")

    # 如果没有找到chromedriver.exe，尝试下载
    if chrome_path:
        chrome_version = get_chrome_version(chrome_path)
        if chrome_version:
            print(f"尝试下载与Chrome版本 {chrome_version} 匹配的ChromeDriver...")
            download_success, downloaded_path = download_chromedriver(chrome_version)
            if download_success:
                return True, downloaded_path

    # 如果无法获取Chrome版本或下载失败，尝试下载最新版本
    print("尝试下载最新版本的ChromeDriver...")
    download_success, downloaded_path = download_chromedriver()
    if download_success:
        return True, downloaded_path

    print("未找到chromedriver.exe且下载失败")
    return False, None


# 查找360浏览器路径的辅助函数
def find_360_browser_path():
    """查找360浏览器可执行文件的路径"""
    username = os.getenv("USERNAME", "Administrator")
    exe_list = [
        r"C:\Program Files (x86)\360\360se6\Application\360se.exe",
        r"C:\Program Files\360\360se6\Application\360se.exe",
        r"D:\360浏览器\360se6\Application\360se.exe",
        r"E:\360浏览器\360se6\Application\360se.exe",
        rf"C:\Users\{username}\AppData\Roaming\360se6\Application\360se.exe",
        rf"C:\Users\{username}\AppData\Local\360Chrome\Chrome\Application\360chrome.exe",
        r"C:\Program Files (x86)\360\360chrome\Chrome\Application\360chrome.exe",
        r"C:\Program Files\360\360chrome\Chrome\Application\360chrome.exe"
    ]
    
    for path in exe_list:
        if os.path.isfile(path):
            print(f"找到360浏览器: {path}")
            return path
    
    # 如果以上路径都没找到，尝试根据系统环境变量查找
    program_files = os.environ.get('PROGRAMFILES', r'C:\Program Files')
    program_files_x86 = os.environ.get('PROGRAMFILES(X86)', r'C:\Program Files (x86)')
    additional_paths = [
        os.path.join(program_files, '360', '360se6', 'Application', '360se.exe'),
        os.path.join(program_files_x86, '360', '360se6', 'Application', '360se.exe'),
        os.path.join(program_files, '360', '360chrome', 'Chrome', 'Application', '360chrome.exe'),
        os.path.join(program_files_x86, '360', '360chrome', 'Chrome', 'Application', '360chrome.exe')
    ]
    
    for path in additional_paths:
        if os.path.isfile(path):
            print(f"找到360浏览器: {path}")
            return path
    
    return None

# 检查并准备浏览器驱动 (通用版)
def check_and_prepare_driver(browser_type='chrome', is_packed=False):
    """检查浏览器驱动是否存在并与浏览器版本匹配，否则下载匹配的版本
    
    Args:
        browser_type (str): 浏览器类型，支持 'chrome', 'edge', '360'
        is_packed (bool): 是否是打包后的exe运行模式
    
    Returns:
        tuple: (是否成功, 驱动文件路径)，如果失败则返回(False, None)
    """
    print(f"检查{browser_type}浏览器驱动...")
    
    # 根据运行模式确定drivers目录路径
    if is_packed and hasattr(sys, '_MEIPASS'):
        # 打包成exe时，使用与可执行文件同目录的drivers文件夹
        exe_dir = Path(os.path.dirname(sys.executable))
        drivers_dir = exe_dir / "drivers"
    else:
        # 正常运行Python脚本时，使用current_directory下的drivers目录
        drivers_dir = os.path.join(current_directory, 'drivers')
    
    # 确保drivers目录存在
    if not os.path.exists(drivers_dir):
        try:
            os.makedirs(drivers_dir)
            print(f"创建drivers目录: {drivers_dir}")
        except Exception as e:
            print(f"创建drivers目录失败: {str(e)}")
            # 如果创建失败，尝试使用临时目录作为备选
            temp_dir = os.path.join(os.getenv('TEMP', 'C:\\Windows\\Temp'), 'rpa_drivers')
            drivers_dir = temp_dir
            if not os.path.exists(drivers_dir):
                os.makedirs(drivers_dir)
                print(f"使用临时drivers目录: {drivers_dir}")
    
    # 根据浏览器类型选择对应的函数和文件名
    if browser_type.lower() == 'edge':
        get_version_func = get_edge_version
        download_driver_func = download_msedgedriver
        driver_file_name = 'msedgedriver.exe'
        browser_name = 'Edge'
        
        # 构建可能的驱动位置列表，优先考虑可执行文件目录
        possible_paths = []
        
        # 添加可执行文件所在目录的drivers（打包模式下优先）
        exe_dir = Path(os.path.dirname(sys.executable))
        possible_paths.append(str(exe_dir / "drivers" / driver_file_name))
        possible_paths.append(str(exe_dir / driver_file_name))
        
        # 添加当前工作目录相关路径
        possible_paths.append(os.path.join(os.getcwd(), driver_file_name))
        possible_paths.append(os.path.join(os.getcwd(), 'drivers', driver_file_name))
        possible_paths.append(os.path.join(os.getcwd(), 'dist', 'drivers', driver_file_name))
        
        # 添加脚本目录相关路径
        if hasattr(sys, '_MEIPASS'):
            possible_paths.append(os.path.join(sys._MEIPASS, 'RPAServer', 'Server', 'drivers', driver_file_name))
            possible_paths.append(os.path.join(sys._MEIPASS, 'drivers', driver_file_name))
        else:
            possible_paths.append(os.path.join(current_directory, driver_file_name))
            possible_paths.append(os.path.join(os.path.dirname(current_directory), 'drivers', driver_file_name))
        
        # 添加其他可能的路径
        possible_paths.append(os.path.join('e:\\', driver_file_name))
    elif browser_type.lower() == '360':
        get_version_func = get_360_browser_kernel_version  # 使用专门的函数获取360浏览器内核版本
        download_driver_func = download_chromedriver_360
        driver_file_name = 'chromedriver_360.exe'
        browser_name = '360浏览器'
        # 可能的驱动位置列表
        possible_paths = [
            os.path.join(current_directory, driver_file_name),  # 当前目录
            os.path.join(os.path.dirname(current_directory), 'drivers', driver_file_name),  # 上级目录的drivers
            os.path.join('e:\\', driver_file_name),  # E盘根目录
            os.path.join(os.path.dirname(sys.executable), 'drivers', driver_file_name),  # 可执行文件所在目录的drivers
            os.path.join(os.getcwd(), 'dist\\drivers', driver_file_name)  # 当前工作目录的dist\drivers
        ]
    else:  # 默认使用Chrome
        get_version_func = get_chrome_version
        download_driver_func = download_chromedriver
        driver_file_name = 'chromedriver.exe'
        browser_name = 'Chrome'
        # 可能的驱动位置列表
        possible_paths = [
            os.path.join(current_directory, driver_file_name),  # 当前目录
            os.path.join(os.path.dirname(current_directory), 'drivers', driver_file_name),  # 上级目录的drivers
            os.path.join('e:\\', driver_file_name),  # E盘根目录
        ]
    
    # 检查drivers目录中是否有对应的驱动文件
    driver_path = os.path.join(drivers_dir, driver_file_name)
    if os.path.exists(driver_path):
        print(f"找到{driver_file_name}: {driver_path}")
        
        # 获取浏览器版本和驱动版本，检查是否匹配
        browser_version = None
        if browser_type.lower() == 'edge':
            edge_installed, edge_path = is_edge_installed()
            if edge_installed:
                print(f"获取Edge浏览器版本，路径: {edge_path}")
                browser_version = get_edge_version(edge_path)
        elif browser_type.lower() == '360':
            # 使用辅助函数查找360浏览器路径
            browser_path = find_360_browser_path()
            if browser_path:
                print(f"获取360浏览器版本，路径: {browser_path}")
                browser_version = get_version_func(browser_path)
        else:
            chrome_installed, chrome_path = is_chrome_installed()
            if chrome_installed:
                print(f"获取Chrome浏览器版本，路径: {chrome_path}")
                browser_version = get_version_func(chrome_path)
        
        if browser_version:
            driver_version = get_driver_version(driver_path)
            if driver_version and check_browser_version_match(browser_version, driver_version):
                print(f"{driver_file_name}版本 {driver_version} 与{browser_name}版本 {browser_version} 匹配")
                return True, driver_path
            else:
                print(f"{driver_file_name}版本不匹配，需要更新")
        
        # 版本不匹配或无法检查版本匹配时，不返回，继续执行下载逻辑
        print(f"当前{driver_file_name}版本不合适，尝试下载匹配版本...")
        
    # 检查其他可能的驱动位置
    for path in possible_paths:
        if os.path.exists(path):
            print(f"在其他位置找到{driver_file_name}: {path}")
            try:
                # 复制到drivers目录
                import shutil
                shutil.copy2(path, driver_path)
                print(f"已将{driver_file_name}复制到drivers目录: {driver_path}")
                return True, driver_path
            except Exception as e:
                print(f"复制{driver_file_name}失败: {str(e)}")
    
    # 如果没有找到驱动，尝试下载
    browser_version = None
    if browser_type.lower() == 'edge':
        edge_installed, edge_path = is_edge_installed()
        if edge_installed:
            print(f"下载Edge驱动前获取版本，路径: {edge_path}")
            browser_version = get_version_func(edge_path)
    elif browser_type.lower() == '360':
        # 使用辅助函数查找360浏览器路径
        browser_path = find_360_browser_path()
        if browser_path:
            print(f"下载360驱动前获取版本，路径: {browser_path}")
            browser_version = get_version_func(browser_path)
    else:
        chrome_installed, chrome_path = is_chrome_installed()
        if chrome_installed:
            print(f"下载Chrome驱动前获取版本，路径: {chrome_path}")
            browser_version = get_version_func(chrome_path)
    
    # 对所有浏览器类型，如果获取到了浏览器版本，尝试下载匹配的驱动
    if browser_version:
        print(f"尝试下载与{browser_name}版本 {browser_version} 匹配的{driver_file_name}...")
        download_success, downloaded_path = download_driver_func(browser_version)
        if download_success:
            return True, downloaded_path
    
    # 如果无法获取浏览器版本或下载失败，尝试下载最新版本
    print(f"尝试下载最新版本的{driver_file_name}...")
    download_success, downloaded_path = download_driver_func()
    if download_success:
        return True, downloaded_path
    
    print(f"未找到{driver_file_name}且下载失败")
    return False, None

# RPAServer/RPA/rpa_config.py
import os
import sys
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.options import Options as EdgeOptions

# ---------- 原来就有的变量 ----------
# FILE_PATH_TXT = ...
# credentials = ...


import threading
import time
from selenium.common.exceptions import WebDriverException, NoSuchWindowException, InvalidSessionIdException
import sys

class DriverManager:
    """WebDriver 管理器，支持同时管理多个系统的 driver 实例"""
    _driver = None  # 实际 driver 实例
    _current_mode = None  # 记录当前 driver 对应的 mode（防止重复创建）
    _monitor_threads = {}  # 存储不同系统的监控线程
    _stop_monitoring = {}  # 存储不同系统的停止监控标志
    _system_windows = {}  # 存储不同系统的窗口句柄
    _skip_detection = False  # 全局标志，用于控制是否跳过页面检测

    @staticmethod
    def _chrome_driver():
        """构造 Chrome driver"""
        # 检查Chrome浏览器和驱动版本是否匹配
        chrome_installed, chrome_path = is_chrome_installed()
        if not chrome_installed:
            print("未找到Chrome浏览器，无法进行版本检查")
        else:
            # 获取Chrome浏览器版本
            chrome_version = get_chrome_version(chrome_path)
            if chrome_version:
                print(f"当前Chrome浏览器版本: {chrome_version}")
            else:
                print("无法获取Chrome浏览器版本")
        
        # 获取驱动路径 - 适配打包成exe的情况
        try:
            # 优先使用绝对路径查找
            if hasattr(sys, '_MEIPASS'):
                # 打包成exe时，使用临时解压目录下的驱动
                # 假设驱动已随应用一起打包
                base_path = Path(sys._MEIPASS)
                driver_path = base_path / "RPAServer" / "Server" / "drivers" / "chromedriver.exe"
            else:
                # 正常运行Python脚本时的路径
                driver_path = Path(__file__).parent.parent / "Server" / "drivers" / "chromedriver.exe"
            
            # 如果上述路径不存在，尝试使用相对路径
            if not driver_path.exists():
                # 尝试使用相对于当前工作目录的路径
                driver_path = Path(os.getcwd()) / "RPAServer" / "Server" / "drivers" / "chromedriver.exe"
                if not driver_path.exists():
                    # 尝试使用与可执行文件同目录的drivers目录
                    executable_dir = Path(os.path.dirname(sys.executable))
                    driver_path = executable_dir / "drivers" / "chromedriver.exe"
        except Exception as e:
            print(f"获取驱动路径时出错: {str(e)}")
            # 作为最后的备选，使用之前的路径构建方式
            driver_path = Path(__file__).parent.parent / "Server" / "drivers" / "chromedriver.exe"
            
        print(f"使用的Chrome驱动路径: {driver_path}")
        
        # 检查驱动文件是否存在
        if not driver_path.exists():
            print(f"警告: 未找到ChromeDriver文件: {driver_path}")
            print("请从以下链接下载与您Chrome浏览器版本匹配的驱动:")
            print("https://chromedriver.chromium.org/downloads")
            print("下载后请将chromedriver.exe放置到drivers目录下")
        else:
            # 获取驱动版本
            driver_version = get_driver_version(str(driver_path))
            if driver_version and chrome_version:
                # 检查版本是否匹配
                if not check_chrome_version_match(chrome_version, driver_version):
                    print(f"警告: Chrome浏览器版本({chrome_version})与ChromeDriver版本({driver_version})不匹配!")
                    # 提取Chrome主版本号
                    chrome_major = chrome_version.split('.')[0]
                    print(f"尝试自动下载与Chrome {chrome_major}版本匹配的ChromeDriver...")
                    
                    # 尝试自动下载匹配的驱动
                    download_success, downloaded_path = download_chromedriver(chrome_version)
                    if download_success:
                        print(f"ChromeDriver下载成功并已更新到匹配的版本: {downloaded_path}")
                        # 更新驱动路径为新下载的驱动
                        driver_path = Path(downloaded_path)
                    else:
                        print(f"自动下载失败，请手动从以下链接下载与Chrome {chrome_major}版本匹配的ChromeDriver:")
                        print(f"建议下载链接: https://chromedriver.chromium.org/downloads\n或直接访问: https://storage.googleapis.com/chrome-for-testing-public/")
                        print("下载后请将chromedriver.exe替换到drivers目录下")
            else:
                print("无法完成浏览器与驱动的版本匹配检查")
        
        # 创建浏览器选项
        options = ChromeOptions()
        options.add_argument('--no-sandbox')  # 禁用沙盒
        options.add_experimental_option('detach', True)

        options.add_argument('--ignore-certificate-errors')
        options.add_argument('--ignore-ssl-errors')
        options.add_argument('--disable-web-security')
        # 提高稳定性
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-gpu')
        # 禁用扩展和通知
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-notifications')
        # 设置日志级别
        options.add_argument('--log-level=3')

        # 禁用自动化控制提示
        options.add_experimental_option('excludeSwitches', ['enable-automation'])
        options.add_experimental_option('useAutomationExtension', False)
        
        service = ChromeService(executable_path=str(driver_path))
        return webdriver.Chrome(service=service, options=options)

    @staticmethod
    def _edge_driver():
        """构造 Edge driver"""
        # 检查Edge浏览器和驱动版本是否匹配
        edge_installed, edge_path = is_edge_installed()
        if not edge_installed:
            print("未找到Edge浏览器，无法进行版本检查")
        else:
            # 获取Edge浏览器版本
            edge_version = get_edge_version(edge_path)
            if edge_version:
                print(f"当前Edge浏览器版本: {edge_version}")
            else:
                print("无法获取Edge浏览器版本")
        
        # 适配打包成exe的情况，设置正确的驱动路径
        try:
            # 使用通用驱动检查和准备函数，但传入当前运行模式信息
            success, driver_path = check_and_prepare_driver("Edge", is_packed=hasattr(sys, '_MEIPASS'))
            print(f"使用的Edge驱动路径: {driver_path}")
            
            # 检查驱动文件是否存在
            if not Path(driver_path).exists():
                print(f"警告: 未找到EdgeDriver文件: {driver_path}")
                print("请从以下链接下载与您Edge浏览器版本匹配的驱动:")
                print("https://developer.microsoft.com/en-us/microsoft-edge/tools/webdriver/")
                print("下载后请将msedgedriver.exe放置到drivers目录下")
        except Exception as e:
            print(f"处理Edge驱动时出错: {str(e)}")
            # 抛出异常以便上层函数处理
            raise
        
        # 创建浏览器选项
        options = EdgeOptions()
        options.add_argument('--no-sandbox')  # 禁用沙盒模型
        options.add_experimental_option('detach', True)

        options.add_argument('--ignore-certificate-errors')
        options.add_argument('--ignore-ssl-errors')
        options.add_argument('--disable-web-security')
        # 提高稳定性
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-gpu')
        # 禁用扩展和通知
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-notifications')
        # 设置日志级别
        options.add_argument('--log-level=3')
        options.add_argument("--disable-blink-features=AutomationControlled")
        # 禁用自动化控制提示
        options.add_experimental_option('excludeSwitches', ['enable-automation'])
        options.add_experimental_option('useAutomationExtension', False)
        
        print(Path(__file__).parent)
        service = EdgeService(executable_path=str(driver_path))
        return webdriver.Edge(service=service, options=options)

    @staticmethod
    def _browser360_driver(initial_url=None):
        """360 安全浏览器（本质是 Chromium 内核）
        
        Args:
            initial_url (str, optional): 浏览器启动时打开的初始URL
        """
        try:
            # 1. 找到 360 浏览器可执行文件 - 使用我们添加的辅助函数
            exe_path = find_360_browser_path()
            if not exe_path:
                print("未通过辅助函数找到360浏览器，尝试使用备选路径")
                # 如果辅助函数没找到，使用备选路径列表
                username = os.getenv("USERNAME", "Administrator")
                exe_list = [
                    r"C:\Program Files (x86)\360\360se6\Application\360se.exe",
                    r"C:\Program Files\360\360se6\Application\360se.exe",
                    r"D:\360浏览器\360se6\Application\360se.exe",
                    r"E:\360浏览器\360se6\Application\360se.exe",
                    rf"C:\Users\{username}\AppData\Roaming\360se6\Application\360se.exe",
                    rf"C:\Users\{username}\AppData\Local\360Chrome\Chrome\Application\360chrome.exe"
                ]
                exe_path = next((p for p in exe_list if os.path.isfile(p)), None)
                
            if not exe_path:
                raise FileNotFoundError("未找到360浏览器安装路径")
            
            print(f"使用的360浏览器路径: {exe_path}")
            
            # 获取360浏览器版本（使用与Chrome类似的方法）
            try:
                # 360浏览器是基于Chromium的，所以可以使用相同的版本获取方法
                browser_version = get_chrome_version(exe_path)
                if browser_version:
                    print(f"当前360浏览器版本: {browser_version}")
                else:
                    print("无法获取360浏览器版本")
            except Exception as e:
                print(f"获取360浏览器版本失败: {str(e)}")
                browser_version = None
            
            # 2. 用 chrome 的 driver 指向 360 浏览器二进制
            options = ChromeOptions()  # 使用ChromeOptions代替Options
            options.add_argument('--no-sandbox')  # 禁用沙盒
            options.add_experimental_option('detach', True)

            options.add_argument('--ignore-certificate-errors')
            options.add_argument('--ignore-ssl-errors')
            options.add_argument('--disable-web-security')
            # 提高稳定性
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-gpu')
            # 禁用扩展和通知
            options.add_argument('--disable-extensions')
            options.add_argument('--disable-notifications')
            # 设置日志级别
            options.add_argument('--log-level=3')
            # 禁用自动化控制提示
            options.add_experimental_option('excludeSwitches', ['enable-automation'])
            options.add_experimental_option('useAutomationExtension', False)

            options.binary_location = exe_path
            options.add_argument("--disable-blink-features=AutomationControlled")
            
            # 设置启动时打开的页面
            if initial_url:
                # 创建一个全新的临时用户数据目录，避免使用已有配置
                temp_profile_dir = tempfile.mkdtemp(suffix='_360_profile')
                options.add_argument(f'--user-data-dir={temp_profile_dir}')
                print(f"使用临时用户数据目录: {temp_profile_dir}")
                
                # 使用ChromeOptions的prefs设置启动页面
                prefs = {
                    'homepage': initial_url,
                    'homepage_is_newtabpage': False,
                    'browser.startup.homepage': initial_url,
                    'browser.startup.page': 1,  # 1表示打开主页
                    'session.restore_on_startup': 0  # 不恢复上次会话
                }
                options.add_experimental_option('prefs', prefs)
                
                # 同时使用多个参数确保强制打开指定页面
                options.add_argument(f'--homepage={initial_url}')
                options.add_argument(f'--app={initial_url}')
                options.add_argument('--no-first-run')  # 跳过首次运行设置
                options.add_argument('--no-default-browser-check')  # 跳过默认浏览器检查
            
            # 定义drivers_dir变量，避免未定义错误
            current_directory = os.path.dirname(os.path.abspath(__file__))
            drivers_dir = os.path.join(current_directory, 'drivers')
            
            # 使用通用驱动检查和准备函数
            success, driver_path = check_and_prepare_driver("360")
            if not success or not driver_path:
                print("获取360浏览器驱动失败，将使用默认路径")
                # 设置默认驱动路径，考虑多种可能的位置
                default_driver_paths = [
                    os.path.join(drivers_dir, 'chromedriver_360.exe'),
                    os.path.join(drivers_dir, '360', 'chromedriver.exe'),
                    os.path.join(os.path.dirname(current_directory), 'drivers', 'chromedriver_360.exe'),
                    os.path.join(os.path.dirname(current_directory), 'drivers', '360', 'chromedriver.exe'),
                    os.path.join(os.getcwd(), 'drivers', 'chromedriver_360.exe'),
                    os.path.join(os.getcwd(), 'drivers', '360', 'chromedriver.exe')
                ]
                
                # 查找实际存在的驱动文件
                for path in default_driver_paths:
                    if os.path.exists(path):
                        driver_path = path
                        print(f"找到备用360浏览器驱动: {driver_path}")
                        break
                
                # 如果仍然没有找到，使用主Chrome驱动作为备选
                if not driver_path or not os.path.exists(driver_path):
                    chrome_driver_path = os.path.join(drivers_dir, 'chromedriver.exe')
                    if os.path.exists(chrome_driver_path):
                        driver_path = chrome_driver_path
                        print(f"未找到专用360驱动，使用Chrome驱动作为备选: {driver_path}")
            
            if not driver_path or not os.path.exists(driver_path):
                raise FileNotFoundError(f"未找到360浏览器驱动文件")
            
            print(f"使用的360浏览器驱动路径: {Path(driver_path).resolve()}")
            print(f"驱动文件是否存在: {Path(driver_path).exists()}")
            
            service = ChromeService(executable_path=str(driver_path))
            # 添加service日志级别设置
            service.log_path = os.path.join(os.getenv('TEMP', 'C:\Windows\Temp'), 'chromedriver_360.log')
            
            try:
                # 尝试创建driver实例
                driver = webdriver.Chrome(service=service, options=options)
                print("成功创建360浏览器WebDriver实例")
                # 由于已经通过ChromeOptions的prefs和--homepage参数设置了初始URL
                if initial_url:
                    print(f"已通过prefs和--homepage参数设置初始URL: {initial_url}")
                return driver
            except Exception as e:
                print(f"创建360浏览器WebDriver实例失败: {str(e)}")
                # 尝试不使用service参数（某些版本兼容性问题）
                print("尝试不使用service参数创建WebDriver实例...")
                driver = webdriver.Chrome(executable_path=str(driver_path), options=options)
                print("成功创建360浏览器WebDriver实例")
                # 由于已经通过ChromeOptions的prefs和--homepage参数设置了初始URL
                if initial_url:
                    print(f"已通过prefs和--homepage参数设置初始URL: {initial_url}")
                return driver
        except Exception as e:
            print(f"360浏览器初始化失败: {str(e)}")
            # 提供更具体的错误信息给用户
            print("\n请确认以下几点：")
            print("1. 360浏览器已正确安装")
            print("2. 已下载与360浏览器版本匹配的ChromeDriver")
            print("3. 驱动文件已放置在正确的位置")
            print("建议的驱动文件放置位置:")
            print("   - 与主程序同目录的drivers文件夹下")
            raise
    
    @classmethod
    def _reopen_system_page(cls, system_type):
        """重新打开指定系统的页面
        
        Args:
            system_type: 系统类型，如 'oa' 或 'gld'
        """
        try:
            # 确保driver存在
            if not cls._driver:
                print(f"Driver不存在，重新创建...")
                # 创建新的driver实例，但不强制关闭已有实例
                cls._driver = cls.get_driver(cls._current_mode, force_new=False)
            
            # 定义系统URL映射
            system_urls = {
                'oa': "https://oa.gzmcg.com/seeyon/index.jsp",
                'gld': "http://www.gzmcgsyb.com:8888/"
            }
            
            # 获取系统URL
            url = system_urls.get(system_type)
            if not url:
                print(f"未知的系统类型: {system_type}")
                return
            
            # 保存当前窗口句柄，以便稍后恢复
            original_handle = cls._driver.current_window_handle
            
            # 打开新窗口
            cls._driver.execute_script("window.open()")
            # 获取新打开窗口的句柄（最后一个）
            new_window_handle = cls._driver.window_handles[-1]
            
            # 切换到新窗口
            cls._driver.switch_to.window(new_window_handle)
            
            # 打开系统登录页面
            print(f"在新窗口中打开{system_type}系统页面: {url}")
            cls._driver.get(url)
            
            # 对于OA系统，需要清空cookie并重新登录
            if system_type == 'oa':
                print("清空OA页面cookie...")
                cls._driver.delete_all_cookies()
                
                # 重置OA登录状态，确保login_oa会重新执行登录
                print("重置OA登录状态...")
                # 直接使用全局credentials实例
                global credentials
                credentials.set_oa_login_status(False)
                # 不重置has_oa_web_tab，因为我们已经在当前窗口中
                # 而是直接将当前窗口标记为OA页面
                credentials.has_oa_web_tab = True
                
                # 刷新页面
                cls._driver.refresh()
                print("重新登录OA系统...")
                from RPAServer.RPA.login_oa_gld import login_oa
                
                # 在调用login_oa前，临时禁用OA系统的监控启动
                # 因为我们已经在_monitor_page_status中处理了监控的重启
                # 这里通过临时修改start_monitoring方法来避免重复启动
                original_start_monitoring = cls.start_monitoring
                
                def temp_start_monitoring(system_type_param):
                    # 仅打印日志，不真正启动监控
                    if system_type_param == 'oa':
                        print(f"临时禁用login_oa中的OA监控启动，将在_monitor_page_status中统一处理")
                    else:
                        # 非OA系统仍使用原始方法
                        original_start_monitoring(system_type_param)
                
                try:
                    # 替换方法
                    cls.start_monitoring = temp_start_monitoring
                    # 调用login_oa进行登录，login_oa会使用当前窗口
                    result = login_oa(cls._current_mode)
                    print(f"OA登录结果: {result['message']}")
                finally:
                    # 恢复原始方法
                    cls.start_monitoring = original_start_monitoring
            
            # 保存新窗口句柄
            cls.save_system_window(system_type, new_window_handle)
            print(f"已重新保存{system_type}系统窗口句柄")
            
            # 切回原始窗口，避免干扰用户操作
            cls._driver.switch_to.window(original_handle)
            
            print(f"{system_type}系统页面已成功重新打开")
            
        except Exception as e:
            print(f"重新打开{system_type}系统页面时出错: {str(e)}")
            
            # 尝试显示错误消息
            try:
                import ctypes
                ctypes.windll.user32.MessageBoxW(
                    0,
                    f"重新打开{system_type}系统页面失败: {str(e)}\n请手动重新打开页面。",
                    "页面恢复失败",
                    0x10 | 0x01  # MB_ICONERROR | MB_OK
                )
            except:
                pass

    # -------------------------------------------------
    # 对外暴露的唯一接口
    # -------------------------------------------------
    @classmethod
    def check_page_exists(cls, system_type, full_check=False, allow_switch=True):
        """检查指定系统的页面是否存在
        
        Args:
            system_type: 系统类型，如 'oa' 或 'gld'
            full_check: 是否进行完整检查
            allow_switch: 是否允许切换页面（当full_check=True时生效）
        
        Returns:
            bool: 如果页面存在返回True，否则返回False
        """
        # 如果设置了跳过检测，则直接返回True
        if cls._skip_detection:
            return True
        
        try:
            # 检查driver是否存在
            if not cls._driver:
                print(f"{system_type}系统driver不存在")
                return False
            
            # 获取保存的窗口句柄
            window_handle = cls.get_system_window(system_type)
            if not window_handle:
                print(f"未找到保存的{system_type}系统窗口句柄")
                return False
            
            # 检查窗口句柄是否仍然有效（这是轻量级检查，不会切换标签页）
            current_handles = cls._driver.window_handles
            if window_handle not in current_handles:
                print(f"{system_type}系统窗口已关闭")
                return False
            
            # 只有在full_check为True时才进行完整检查
            if full_check:
                # 如果当前已经在目标窗口，就不需要切换了
                if cls._driver.current_window_handle == window_handle:
                    try:
                        # 直接获取标题验证
                        title = cls._driver.title
                        return True
                    except (WebDriverException, NoSuchWindowException, InvalidSessionIdException) as e:
                        print(f"验证{system_type}系统页面时出错: {str(e)}")
                        return False
                
                # 如果允许切换页面，则进行切换验证
                if allow_switch:
                    # 如果不在目标窗口，则进行切换验证
                    original_handle = cls._driver.current_window_handle
                    try:
                        # 尝试切换到该窗口
                        cls._driver.switch_to.window(window_handle)
                        
                        # 执行一个简单的操作来验证页面是否正常
                        try:
                            title = cls._driver.title
                            # 立即切回原来的窗口，减少闪烁时间
                            cls._driver.switch_to.window(original_handle)
                            return True
                        except (WebDriverException, NoSuchWindowException, InvalidSessionIdException) as e:
                            print(f"验证{system_type}系统页面时出错: {str(e)}")
                            # 出错也要切回原来的窗口
                            cls._driver.switch_to.window(original_handle)
                            return False
                    except Exception as e:
                        print(f"切换到{system_type}系统窗口时出错: {str(e)}")
                        return False
            
            # 默认只进行轻量级检查，不切换标签页
            return True
            
        except Exception as e:
            print(f"检查{system_type}系统页面存在性时发生异常: {str(e)}")
            return False

    @classmethod
    def get_driver(cls, mode: str = None, *, default_browser: str = "Chrome", initial_url=None, force_new: bool = False):
        """
        mode 取值:
            "Chrome" | "Edge浏览器" | "360浏览器"
        
        Args:
            mode (str, optional): 浏览器类型
            default_browser (str, optional): 默认浏览器类型
            initial_url (str, optional): 浏览器启动时打开的初始URL
            force_new (bool, optional): 是否强制创建新的浏览器实例，默认为False
        """
        if mode is None:
            mode = default_browser

        # 已创建且 mode 一致，直接返回
        if cls._driver and cls._current_mode == mode and not force_new:
                return cls._driver

        # 若已创建但 mode 不同或强制创建新实例，先关掉旧的再新建
        if cls._driver and (cls._current_mode != mode or force_new):
                cls._driver.quit()
                cls._driver = None
                cls._current_mode = None

        # 映射表：浏览器名称 -> 构造方法
        mapping = {
            "Chrome": cls._chrome_driver,
            "Edge浏览器": cls._edge_driver,
            "360浏览器": cls._browser360_driver
        }

        if mode not in mapping:
            raise ValueError(f"不支持的浏览器 mode: {mode}")

        # 调用对应的浏览器构造方法，如果是360浏览器，传递initial_url参数
        if mode == "360浏览器":
            cls._driver = mapping[mode](initial_url)
        else:
            # 对于其他浏览器，先创建driver实例，然后再打开URL
            cls._driver = mapping[mode]()
            if initial_url:
                print(f"打开初始URL: {initial_url}")
                cls._driver.get(initial_url)
                
        cls._current_mode = mode
        return cls._driver
        
    @classmethod
    def save_system_window(cls, system_type, window_handle):
        """保存系统窗口句柄
        
        Args:
            system_type: 系统类型，如 'oa' 或 'gld'
            window_handle: 窗口句柄
        """
        cls._system_windows[system_type] = window_handle
        print(f"已保存{system_type}系统窗口句柄")

    @classmethod
    def get_system_window(cls, system_type):
        """获取保存的系统窗口句柄
        
        Args:
            system_type: 系统类型，如 'oa' 或 'gld'
        
        Returns:
            str: 窗口句柄，如果不存在则返回None
        """
        return cls._system_windows.get(system_type)

    @classmethod
    def set_skip_detection(cls, skip=True):
        """设置是否跳过页面检测（用于表单填写等操作时）"""
        cls._skip_detection = skip

    @classmethod
    def _monitor_page_status(cls, system_type):
        """监测指定系统页面的状态（内部方法）
        
        Args:
            system_type: 系统类型，如 'oa' 或 'gld'
        """
        check_counter = 0
        full_check_interval = 30  # 降低完整检查频率，每检查30次才进行一次完整检查
        
        while not cls._stop_monitoring.get(system_type, False):
            check_counter += 1
            
            # 决定是进行轻量级检查还是完整检查
            # 默认使用轻量级检查，极少进行完整检查
            full_check = (check_counter % full_check_interval == 0)
            
            try:
                # 检查页面是否存在，设置allow_switch=False避免影响用户操作
                if not cls.check_page_exists(system_type, full_check=full_check, allow_switch=False):
                    # 页面不存在，尝试检查是否所有窗口都被关闭
                    if cls._driver:
                        try:
                            # 获取所有窗口句柄
                            all_handles = cls._driver.window_handles
                            # 如果没有任何窗口句柄，说明所有窗口都被关闭
                            if not all_handles:
                                print("检测到所有浏览器窗口都已关闭，程序将自动退出...")
                                # 显示提示消息
                                try:
                                    import ctypes
                                    ctypes.windll.user32.MessageBoxW(
                                        0,
                                        "所有浏览器窗口已关闭，程序将自动退出。",
                                        "程序退出",
                                        0x40 | 0x01  # MB_ICONINFORMATION | MB_OK
                                    )
                                except:
                                    pass
                                # 退出程序
                                cls._auto_exit_program()
                                return
                        except (WebDriverException, InvalidSessionIdException):
                            # 如果获取窗口句柄失败，可能是会话已失效，也视为所有窗口都被关闭
                            print("检测到浏览器会话已失效，程序将自动退出...")
                            cls._auto_exit_program()
                            return
                    
                    # 页面不存在但还有其他窗口，尝试重新打开页面
                    print(f"{system_type}系统页面已关闭，尝试重新打开...")
                    
                    # 先停止监控，避免在重新打开页面过程中再次触发监控逻辑
                    cls.stop_monitoring(system_type)
                    
                    # 重新打开页面
                    cls._reopen_system_page(system_type)
                    
                    # 等待一段时间让页面加载完成
                    time.sleep(2)
                    
                    # 重新启动监控
                    cls.start_monitoring(system_type)
            except Exception as e:
                print(f"监控{system_type}系统页面时发生异常: {str(e)}")
            
            # 延长检查间隔到5秒一次，减少系统负担和闪烁频率
            for _ in range(5):
                if cls._stop_monitoring.get(system_type, False):
                    break
                time.sleep(1)

    @classmethod
    def quit_driver(cls):
        """主动关闭 driver"""
        # 停止所有监控线程
        for system_type in list(cls._monitor_threads.keys()):
            cls.stop_monitoring(system_type)
            
        if cls._driver:
                cls._driver.quit()
                cls._driver = None
                cls._current_mode = None
                cls._system_windows = {}
                cls._monitor_threads = {}
                cls._stop_monitoring = {}

    @classmethod
    def start_monitoring(cls, system_type):
        """启动监控指定系统的页面
        
        Args:
            system_type: 系统类型，如 'oa' 或 'gld'
        """
        # 先停止已有的监控线程
        if system_type in cls._monitor_threads:
            cls.stop_monitoring(system_type)
            
        # 设置停止标志为False
        cls._stop_monitoring[system_type] = False
        
        # 创建并启动新的监控线程
        thread = threading.Thread(target=cls._monitor_page_status, args=(system_type,), daemon=True)
        cls._monitor_threads[system_type] = thread
        thread.start()
        print(f"已启动{system_type}系统页面监控")

    @classmethod
    def stop_monitoring(cls, system_type):
        """停止监控指定系统的页面"""
        cls._stop_monitoring[system_type] = True
        if system_type in cls._monitor_threads:
            thread = cls._monitor_threads[system_type]
            if thread.is_alive() and thread != threading.current_thread():
                thread.join(timeout=2)  # 等待线程结束，最多等待2秒
            del cls._monitor_threads[system_type]
            print(f"已停止{system_type}系统页面监控")

    @classmethod
    def _show_page_closed_message(cls, system_type):
        """显示页面关闭的提示消息，确保在非主线程中也能正常显示
        
        Args:
            system_type: 系统类型，如 'oa' 或 'gld'
        """
        # 确保消息被打印到控制台
        print(f"{system_type.upper()}系统页面被关闭，正在重新打开...")
        
        message = f"{system_type.upper()}系统页面被关闭，正在重新打开..."
        title = "系统页面恢复"
        
        # 尝试使用ctypes显示消息框，这是最可靠的方法
        try:
            import ctypes
            # 使用MessageBoxW并设置标志确保消息框是模态的并等待用户响应
            # MB_SYSTEMMODAL确保消息框置顶显示
            ctypes.windll.user32.MessageBoxW(
                0,  # hWnd = NULL (桌面窗口)
                message,
                title,
                0x40 | 0x01 | 0x1000  # MB_ICONINFORMATION | MB_OK | MB_SYSTEMMODAL
            )
            return  # 成功显示后直接返回
        except Exception as e:
            print(f"使用ctypes显示消息框失败: {str(e)}")
            
        # 如果ctypes失败，尝试使用tkinter
        try:
            import tkinter as tk
            from tkinter import messagebox
            
            # 创建Tk实例
            root = tk.Tk()
            root.withdraw()  # 隐藏主窗口
            
            # 显示信息消息框
            messagebox.showinfo(
                title=title,
                message=message
            )
            
            # 确保消息框响应后才销毁窗口
            root.destroy()
            return  # 成功显示后直接返回
        except Exception as e:
            print(f"使用tkinter显示消息框失败: {str(e)}")
            
        # 如果所有图形界面方法都失败，确保命令行显示清晰的错误信息
        print("="*50)
        print(f"\t{title}\t")
        print(f"\t{message}\t")
        print("="*50)

    @classmethod
    def _auto_exit_program(cls):
        """当检测到所有浏览器窗口都被关闭时，自动退出程序"""
        try:
            print("执行自动退出程序流程...")
            
            # 停止所有监控线程
            for system_type in list(cls._monitor_threads.keys()):
                cls.stop_monitoring(system_type)
            
            # 关闭driver
            if cls._driver:
                try:
                    cls._driver.quit()
                except:
                    pass
                cls._driver = None
            
            # 调用终止进程方法
            cls._terminate_processes()
        except Exception as e:
            print(f"自动退出程序时出错: {str(e)}")
            # 即使出错也要强制退出
            import sys
            sys.exit(0)
    
    @classmethod
    def _terminate_processes(cls):
        """终止所有进程（内部方法），确保用户有足够时间看到提示消息"""
        try:
            # 导入必要的模块
            import os
            import sys
            import time
            
            # 添加一个小延迟，确保消息框完全显示
            time.sleep(0.5)
            
            print("正在终止程序...")
            
            # 尝试使用最简单可靠的方法退出
            try:
                # 先尝试正常退出
                import psutil

                # 获取当前进程
                current_process = psutil.Process(os.getpid())
                # 先尝试正常终止子进程
                for proc in current_process.children(recursive=True):
                    try:
                        proc.terminate()  # 先尝试优雅终止
                        proc.wait(timeout=1)  # 等待1秒
                    except (psutil.NoSuchProcess, psutil.TimeoutExpired):
                        try:
                            proc.kill()  # 优雅终止失败，强制终止
                        except psutil.NoSuchProcess:
                            pass
                        
                # 终止当前进程
                current_process.terminate()
                current_process.wait(timeout=1)
   
            except Exception as e:
                print(f"正常退出失败: {str(e)}")
                print(f"使用psutil终止进程失败: {str(e)}")
                    # 最后尝试在Windows上使用taskkill命令
                if sys.platform == 'win32':
                    try:
                        import subprocess
                        print("使用taskkill命令强制终止进程")
                        subprocess.call(['taskkill', '/F', '/T', '/PID', str(os.getpid())])
                    except Exception as e:
                        print(f"使用taskkill命令失败: {str(e)}")
                else:
                    # 在其他平台上使用os.kill
                    try:
                        print("使用os.kill()强制终止进程")
                        os.kill(os.getpid(), 9)
                    except Exception as e:
                        print(f"使用os.kill失败: {str(e)}")
                

                            
        except Exception as e:
            print(f"终止进程时发生未预期的错误: {str(e)}")
            # 最后的最后，尝试任何可能的退出方法
            if hasattr(sys, 'exit'):
                sys.exit(0)
            elif hasattr(os, '_exit'):
                os._exit(0)
                