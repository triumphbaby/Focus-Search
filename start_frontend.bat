@echo off
echo Starting Focus-NAS Frontend...
echo.

cd frontend

REM 检查node_modules是否存在
if not exist "node_modules\" (
    echo Installing dependencies...
    call npm install
    echo.
)

REM 设置开发模式
set NODE_ENV=development

REM 启动Vite开发服务器和Electron
echo Starting development server...
call npm run dev

pause
