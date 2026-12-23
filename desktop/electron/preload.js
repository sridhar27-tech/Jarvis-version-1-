/**
 * JARVIS Desktop - Preload Script
 * Exposes safe IPC methods to the renderer process.
 */

const { contextBridge, ipcRenderer } = require('electron');

// Expose protected methods to renderer
contextBridge.exposeInMainWorld('electron', {
  /**
   * Get backend server URL
   */
  getBackendUrl: () => ipcRenderer.invoke('get-backend-url'),
  
  /**
   * Check if backend is running
   */
  checkBackend: () => ipcRenderer.invoke('check-backend'),

  /**
   * Display a native desktop notification
   */
  showNotification: (title, body) =>
    ipcRenderer.invoke('show-notification', { title, body }),
  
  /**
   * Platform information
   */
  platform: process.platform,
  
  /**
   * Version information
   */
  versions: {
    node: process.versions.node,
    chrome: process.versions.chrome,
    electron: process.versions.electron
  }
});

console.log('JARVIS preload script loaded');
