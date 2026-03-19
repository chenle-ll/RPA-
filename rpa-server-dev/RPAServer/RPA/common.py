import requests
import json
import os
import requests
from tkinter import ttk
import tkinter as tk
import aiohttp
import asyncio
import time
from RPAServer.RPA.rpa_config import FILE_PATH_TXT 


# from tqdm import tqdm


header_list = [
    {
        "Content-Type": "application/json"  # 默认请求头
    },
    {
        "Content-Type": "application/json; charset=UTF-8"  # 默认请求头
    },
    {
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"  # 默认请求头
    },
    {
         "Content-Type": "text/html"  # 默认请求头
    }
]

def post_request(url, post_data, cookies,headerType = 0):
    try:
        # 发送 POST 请求，添加超时设置
        if headerType == 1:
            # json
            response = requests.post(url, json=post_data, cookies=cookies, 
                                    headers=header_list[headerType], timeout=30)
        else:
            # data
            response = requests.post(url, data=post_data, cookies=cookies, 
                                    headers=header_list[headerType], timeout=30)

        # 检查响应状态码
        response.raise_for_status()  # 如果响应状态码不是 200，将引发 HTTPError
        response.encoding = 'utf-8-sig'
        
        # 尝试解析JSON响应
        try:
            return json.loads(response.text)
        except json.JSONDecodeError as e:
            print(f"JSON解析错误: {e}")
            print(f"响应内容: {response.text}")
            return None
            
    except requests.exceptions.Timeout:
        print(f"请求超时: {url}")
        return None
    except requests.exceptions.ConnectionError:
        print(f"连接错误: {url}")
        return None
    except requests.exceptions.HTTPError as e:
        print(f"HTTP错误: {e}")
        print(f"状态码: {response.status_code if 'response' in locals() else '未知'}")
        return None
    except Exception as err:
        print(f"请求错误: {err}")
        return None

# 生成文件列表连接和请求参数
def montage_to_do_url(item):
    file_list_option = {
        'action': 'FindByKey',
        'controller':'GEPS.AppFrame.BizForms.DTDJEditPage|GEPS.AppFrame.Templates.DynamicBillEditPage|GEPS.AppFrame.BaseBill.EPBSBillEditPage|GTP.AppFrameV2.BaseBill.BillEditPage|GTP.AppFrameV2.Common.BasePage',
        'args':[item['Data1'], item['Key1']]
    }
    url = f"http://www.gzmcgsyb.com:8888/action.ashx?modulecode={item['ModuleFullCode']}&taskid={item['ID']}&tasktype=WF"
   
    return {'option': file_list_option, 'url':url, 'name':item['Name'], 'ID':item['ID']}


class DownloadBox:
    def __init__(self, master):
        self.master = master
        # 设置窗口置顶
        self.master.attributes('-topmost', True)
        self.progress_bar = ttk.Progressbar(master, orient='horizontal', length=400, mode='determinate')
        self.progress_bar.pack(pady=20)

        self.status_label = tk.Label(master, text="")
        self.status_label.pack(pady=10)

        self.download_name = ""

    def update_progress(self, progress):
        self.progress_bar['value'] = progress
        self.master.update_idletasks()
        pass

    # async def download_file(self, url, folder):
    #     filename = os.path.basename(url)
    #     local_filename = os.path.join(folder, filename)

    #     async with aiohttp.ClientSession() as session:
    #         async with session.get(url) as response:
    #             if response.status == 200:
    #                 total_size = int(response.headers.get('content-length', 0))
    #                 os.makedirs(folder, exist_ok=True)

    #                 with open(local_filename, 'wb') as f:
    #                     downloaded_size = 0
    #                     chunk_size = 8192
    #                     while True:
    #                         chunk = await response.content.read(chunk_size)
    #                         if not chunk:
    #                             break
    #                         f.write(chunk)
    #                         downloaded_size += len(chunk)
    #                         if total_size > 0:
    #                             progress = (downloaded_size / total_size) * 100
    #                             self.update_progress(progress)
    #                             # print(progress)
    #                 self.status_label.config(text=f"{local_filename} 下载完成")
    #                 # return 
    #                 self.download_name = filename
    #                 # 下载完成删除进度条和提示框
    #                 # self.progress_bar.pack_forget()
    #                 # self.status_label.pack_forget()
    #             else:
    #                 # self.status_label.config(text=f"{local_filename} 下载失败，状态码: {response.status}")
    #                 print(f"error1: {response}")
    async def download_file(self, url, folder):
        # 4
        filename = os.path.basename(url)
        local_filename = os.path.join(folder, filename)

        timeout = aiohttp.ClientTimeout(total=60)  # 设定超时时间
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as response:
                if response.status == 200:
                    total_size = int(response.headers.get('content-length', 0))
                    os.makedirs(folder, exist_ok=True)

                    with open(local_filename, 'wb') as f:
                        downloaded_size = 0
                        chunk_size = 8192
                        bytes_read = 0  # 新增计数器

                        while True:
                            chunk = await response.content.read(chunk_size)
                            if not chunk:  # 检查是否读取完成
                                break
                            f.write(chunk)
                            downloaded_size += len(chunk)
                            bytes_read += len(chunk)

                            # 超过已知内容大小，强行退出循环
                            if total_size > 0 and bytes_read >= total_size:
                                break

                            if total_size > 0:
                                progress = (downloaded_size / total_size) * 100
                                self.update_progress(progress)

                    self.status_label.config(text=f"{local_filename} 下载完成")
                    self.download_name = filename
                else:
                    print(f"Error: {response.status}")

    async def download_files(self, urls, base_folder, todo_folder):
        # 3
        self.progress_bar['value'] = 0
        self.status_label.config(text='开始下载...')
        for url in urls:
            await self.download_file(url, os.path.join(base_folder, todo_folder))
        self.master.quit()
        # self.master = None

    def download_url(self, download_zip_url, download_option, cookie_dict, base_folder, todo_folder):
        # 1
        self.status_label.config(text='请求后台压缩文件中')
        self.master.update_idletasks()  # 立即更新 UI
        
        # 使用 after 方法确保有时间显示状态
        self.master.after(100, self._start_download, download_zip_url, download_option, cookie_dict, base_folder, todo_folder)

    def _start_download(self, download_zip_url, download_option, cookie_dict, base_folder, todo_folder):
        # 2
        try:
            self.status_label.config(text='正在发送压缩请求...')
            self.master.update_idletasks()
            
            # 尝试多次请求，防止临时网络问题
            max_retries = 3
            retry_count = 0
            file_zip = None
            
            while retry_count < max_retries and file_zip is None:
                if retry_count > 0:
                    self.status_label.config(text=f'请求失败，正在重试 ({retry_count}/{max_retries})...')
                    self.master.update_idletasks()
                    time.sleep(1)  # 等待1秒后重试
                
                file_zip = post_request(download_zip_url, download_option, cookie_dict, 1)
                retry_count += 1
            
            if file_zip is None:
                self.status_label.config(text=f"多次请求失败，请检查网络连接或稍后再试")
                print("多次请求post_request均返回None")
                return
            
            # 检查返回数据结构是否正确
            if not isinstance(file_zip, dict) or 'Data' not in file_zip or 'Result' not in file_zip['Data']:
                self.status_label.config(text="服务器返回数据格式错误")
                print(f"返回数据格式错误: {file_zip}")
                return
            
            self.status_label.config(text='正在下载文件...')
            self.master.update_idletasks()
            
            urls = [f"http://www.gzmcgsyb.com:8888/{file_zip['Data']['Result']}"]
            
            # 在GUI环境中安全地运行异步任务
            try:
                # 改进的事件循环处理方式，确保在任何线程中都能正常工作
                try:
                    # 尝试获取当前事件循环
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        # 如果已有运行中的事件循环，创建新的循环
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        loop.run_until_complete(self.download_files(urls, base_folder, todo_folder))
                        loop.close()
                    else:
                        # 如果没有运行中的事件循环，直接运行
                        asyncio.run(self.download_files(urls, base_folder, todo_folder))
                except RuntimeError:
                    # 在非主线程中，需要显式创建事件循环
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    loop.run_until_complete(self.download_files(urls, base_folder, todo_folder))
                    loop.close()
            except Exception as e:
                # 处理事件循环相关错误
                self.status_label.config(text=f"异步下载错误: {str(e)}")
                print(f"异步下载错误: {e}")
                
                # 尝试使用更简单的方式下载
                try:
                    self.simple_download(urls[0], os.path.join(base_folder, todo_folder))
                except Exception as simple_err:
                    self.status_label.config(text=f"下载失败: {str(simple_err)}")
                    print(f"简单下载方式也失败: {simple_err}")
                    
        except Exception as e:
            self.status_label.config(text=f"请求失败: {str(e)}")
            print(f"_start_download异常: {str(e)}")
            import traceback
            traceback.print_exc()
    
    def simple_download(self, url, folder):
        """备用的同步下载方法，当异步方法失败时使用"""
        try:
            self.status_label.config(text='使用备用方式下载...')
            self.master.update_idletasks()
            
            filename = os.path.basename(url)
            local_filename = os.path.join(folder, filename)
            os.makedirs(folder, exist_ok=True)
            
            response = requests.get(url, stream=True, timeout=60)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            downloaded_size = 0
            
            with open(local_filename, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded_size += len(chunk)
                        if total_size > 0:
                            progress = (downloaded_size / total_size) * 100
                            self.update_progress(progress)
            
            self.status_label.config(text=f"{local_filename} 下载完成")
            self.download_name = filename
            self.master.quit()
            
        except Exception as e:
            self.status_label.config(text=f"备用下载失败: {str(e)}")
            print(f"备用下载失败: {e}")

    def get_download_file_name(self):
        # pass
        return self.download_name
    
def get_path(path):
    # 确保文件存在，否则返回空值
    if not os.path.exists(FILE_PATH_TXT):
        print("路径文件不存在！")
        return None

    try:
        with open(FILE_PATH_TXT, 'r', encoding='utf-8') as f:
            for line in f.readlines():
                # 判断当前行是否以 'authorization_path:' 开始
                if line.startswith(f'{path}:'):
                    # 提取路径值，去除前缀和换行符
                    paths = line.split(f'{path}:', 1)[1].strip()
                    return paths
        
        # 如果没有找到 authorization_path
        print("未找到授权路径！")
        return None

    except Exception as e:
        print(f"读取路径失败: {str(e)}")
        return None
