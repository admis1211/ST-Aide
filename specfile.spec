# -*- mode: python ; coding: utf-8 -*-

import os

block_cipher = None

# 项目路径
project_path = '.'

# 前端资源路径
frontend_path = 'frontend'

# 后端资源路径
backend_path = 'backend'

# 数据文件列表
datas = [
    (frontend_path, 'frontend'),
    (os.path.join(backend_path, 'config.py'), '.'),
    (os.path.join(backend_path, 'utils'), 'utils'),
]

# 隐藏的导入
hiddenimports = [
    'flask',
    'flask_cors',
    'docx',
    'requests',
    'werkzeug',
    'dotenv',
    'sqlite3',
    'webview',
    'webview.platforms.winforms',
]

# 主程序配置
a = Analysis(
    ['main.py'],
    pathex=[project_path],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='SciFiAIChat',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # 关闭控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # icon='icon.ico',  # 可选：添加应用图标
)
