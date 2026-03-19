# -*- mode: python ; coding: utf-8 -*-
import os # 确保导入 os

a = Analysis(
    ['RPAServer/Server/rpa_server.py'], # 路径相对于 .spec 文件
    pathex=['.'], # .spec 文件所在的目录
    binaries=[],
    # 确保源路径是相对于 .spec 文件的正确路径
    # datas=[('E:\PythonProject\RPAServer\static', 'static')], # 绝对路径，不推荐
    # datas=[(os.path.join('RPAServer', 'static'), 'static')], # 相对路径，推荐
    datas = [
        ('RPAServer/static/assets/*', 'static/assets'),  # 打包 assets 文件夹
        ('RPAServer/static/index.html', 'static')        # 打包 index.html
    ],
    hiddenimports=['selenium', 'webdriver_manager', 'psutil'],  # 确保所有依赖都被包含
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='rpa_server',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
