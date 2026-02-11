/**
 * Electron Main Process
 * 主进程 - 负责窗口管理和与后端通信
 */

const { app, BrowserWindow, ipcMain } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

let mainWindow;
let pythonProcess;

// 后端服务配置
const BACKEND_PORT = 8765;
const BACKEND_URL = `http://127.0.0.1:${BACKEND_PORT}`;

/**
 * 启动Python后端服务
 */
function startPythonBackend() {
  const pythonPath = process.env.PYTHON_PATH || 'python';
  const backendScript = path.join(__dirname, '../../backend/main.py');

  console.log('Starting Python backend...');
  pythonProcess = spawn(pythonPath, [backendScript]);

  pythonProcess.stdout.on('data', (data) => {
    console.log(`Backend: ${data}`);
  });

  pythonProcess.stderr.on('data', (data) => {
    console.error(`Backend Error: ${data}`);
  });

  pythonProcess.on('close', (code) => {
    console.log(`Backend process exited with code ${code}`);
  });

  // 等待后端启动
  return new Promise((resolve) => {
    setTimeout(resolve, 3000);
  });
}

/**
 * 创建主窗口
 */
function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    minWidth: 800,
    minHeight: 600,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      enableRemoteModule: false
    },
    frame: true,
    titleBarStyle: 'default',
    backgroundColor: '#1a1a1a',
    show: false
  });

  // 开发环境加载Vite服务器，生产环境加载打包后的文件
  if (process.env.NODE_ENV === 'development') {
    mainWindow.loadURL('http://localhost:3000/src/renderer/index.html');
    mainWindow.webContents.openDevTools();
  } else {
    mainWindow.loadFile(path.join(__dirname, 'renderer/index.html'));
  }

  // 窗口准备好后显示
  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

/**
 * 应用启动
 */
app.whenReady().then(async () => {
  // 启动后端服务
  await startPythonBackend();

  // 创建主窗口
  createWindow();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

/**
 * 应用退出
 */
app.on('window-all-closed', () => {
  // 关闭Python后端
  if (pythonProcess) {
    pythonProcess.kill();
  }

  if (process.platform !== 'darwin') {
    app.quit();
  }
});

/**
 * IPC通信 - 获取后端URL
 */
ipcMain.handle('get-backend-url', () => {
  return BACKEND_URL;
});

/**
 * IPC通信 - 健康检查
 */
ipcMain.handle('health-check', async () => {
  try {
    const response = await fetch(`${BACKEND_URL}/health`);
    return await response.json();
  } catch (error) {
    return { status: 'error', message: error.message };
  }
});

console.log('Electron main process initialized');
