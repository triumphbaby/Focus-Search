@echo off
echo Starting Focus-NAS Backend Server...
echo.

cd backend

REM 检查虚拟环境是否存在
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
    echo.
)

REM 激活虚拟环境
call venv\Scripts\activate.bat

REM 安装依赖
echo Installing dependencies...
pip install -r requirements.txt
echo.

REM 启动服务器
echo Starting FastAPI server...
python main.py

pause
