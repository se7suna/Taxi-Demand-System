@echo off
echo 启动交通可视化系统后端服务...
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到Python，请先安装Python
    pause
    exit /b 1
)

REM 检查依赖是否安装
if not exist "venv\" (
    echo 创建虚拟环境...
    python -m venv venv
)

echo 激活虚拟环境...
call venv\Scripts\activate.bat

echo 安装依赖...
pip install -r requirements.txt

echo.
echo 启动Flask服务...
echo 服务地址: http://localhost:8000
echo 按 Ctrl+C 停止服务
echo.

python app.py

pause

