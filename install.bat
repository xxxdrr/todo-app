@echo off
chcp 65001 >nul
echo ========================================
echo   每日待办清单 - 安装脚本
echo ========================================
echo.

echo [1/3] 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python 3.7+
    pause
    exit /b 1
)
echo ✓ Python已安装

echo.
echo [2/3] 安装依赖包...
pip install -r requirements.txt
if errorlevel 1 (
    echo 错误: 依赖包安装失败
    pause
    exit /b 1
)
echo ✓ 依赖包安装完成

echo.
echo [3/3] 创建桌面快捷方式...
set SCRIPT_DIR=%~dp0
set SCRIPT_PATH=%SCRIPT_DIR%todo_app.py
set PYTHON_PATH=%~dp0python.exe

:: 创建快捷方式
set VBS_SCRIPT=%TEMP%\create_shortcut.vbs
echo Set oWS = WScript.CreateObject("WScript.Shell") > %VBS_SCRIPT%
echo sLinkFile = "%USERPROFILE%\Desktop\待办清单.lnk" >> %VBS_SCRIPT%
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> %VBS_SCRIPT%
echo oLink.TargetPath = "%PYTHON_PATH%" >> %VBS_SCRIPT%
echo oLink.Arguments = "%SCRIPT_PATH%" >> %VBS_SCRIPT%
echo oLink.WorkingDirectory = "%SCRIPT_DIR%" >> %VBS_SCRIPT%
echo oLink.IconLocation = "%SCRIPT_DIR%todo_app.py,0" >> %VBS_SCRIPT%
echo oLink.Description = "每日待办清单" >> %VBS_SCRIPT%
echo oLink.Save >> %VBS_SCRIPT%
cscript //nologo %VBS_SCRIPT%
del %VBS_SCRIPT%

echo ✓ 桌面快捷方式已创建

echo.
echo ========================================
echo   安装完成！
echo ========================================
echo.
echo 使用方法:
echo   1. 双击桌面"待办清单"图标运行
echo   2. 程序会自动开机启动
echo   3. 打开Edge浏览器时会收到任务提醒
echo.
echo 按任意键退出...
pause >nul
