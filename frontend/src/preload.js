/**
 * Preload Script
 * 安全桥接 - 在隔离的上下文中暴露有限的API
 */

const { contextBridge, ipcRenderer } = require('electron');

// 向渲染进程暴露安全的API
contextBridge.exposeInMainWorld('electronAPI', {
  /**
   * 获取后端服务URL
   */
  getBackendUrl: () => ipcRenderer.invoke('get-backend-url'),

  /**
   * 健康检查
   */
  healthCheck: () => ipcRenderer.invoke('health-check'),

  /**
   * 平台信息
   */
  platform: process.platform,

  /**
   * 版本信息
   */
  versions: {
    node: process.versions.node,
    chrome: process.versions.chrome,
    electron: process.versions.electron
  }
});

console.log('Preload script loaded');
