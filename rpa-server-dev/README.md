# OCR

集团 OCR 项目（python， selenium）

# python

创建新环境：python -m venv .Cat
删除旧环境：Remove-Item -Recurse -Force .venv  
(如果出现当前环境没有 python，步骤，先删除旧环境重新创建环境，在安装所有包)

# UV 依赖管理：

输出当前所有安装的包： uv pip freeze > requirements.txt
激活虚拟环境才能安装包
激活： .\.Cat\Scripts\activate
退出环境： deactivate
安装包： uv pip install <包名>
卸载包： uv pip install <包名>
已安装包： uv pip list
冻结依赖： uv pip freeze
安装所有包： uv pip install -r .\requirements.txt

# pyinstaller 打包：

打包成 exe 有两个命令，--onefile 是会创建 spec 文件，如果存在就会覆盖，修改好的.spec 则使用第一个，无.spec 使用第二个
pyinstaller rpa_server.spec
pyinstaller --onefile RPAServer/Server/rpa_server.py

# 运行

先进入虚拟环境 .\.Cat\Scripts\activate
运行：python -m RPAServer.Server.rpa_server

# 错误检查

检查 5000 端口是否被占用 netstat -ano | findstr :5000
我需要检查进程 ID 11600 是什么程序，看看是否是 Flask 服务。 Get-Process -Id 11600 | Select-Object Id, ProcessName, Path
