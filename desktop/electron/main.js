/**
 * JARVIS Desktop - Electron Main Process
 * Manages the main application window and backend server process.
 */

const { app, BrowserWindow, ipcMain, Tray, Menu, nativeImage, Notification } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

let mainWindow;
let backendProcess;
let tray = null;

// Backend server configuration
const BACKEND_PORT = 8000;
const BACKEND_HOST = '127.0.0.1';

/**
 * Start the Python backend server
 */
function startBackend() {
  const backendPath = path.join(__dirname, '..', '..', 'backend', 'main.py');
  
  console.log('Starting JARVIS backend server...');
  console.log('Backend path:', backendPath);
  
  // Start Python backend
  backendProcess = spawn('python', [backendPath], {
    cwd: path.join(__dirname, '..', '..', 'backend'),
    env: { ...process.env }
  });
  
  backendProcess.stdout.on('data', (data) => {
    console.log(`Backend: ${data.toString()}`);
  });
  
  backendProcess.stderr.on('data', (data) => {
    console.error(`Backend Error: ${data.toString()}`);
  });
  
  backendProcess.on('close', (code) => {
    console.log(`Backend process exited with code ${code}`);
  });
  
  // Give the backend time to start
  return new Promise(resolve => setTimeout(resolve, 3000));
}

/**
 * Create the main application window
 */
function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    minWidth: 800,
    minHeight: 600,
    backgroundColor: '#000000',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js')
    },
    title: 'JARVIS AI Assistant',
    icon: path.join(__dirname, '..', 'assets', 'icon.png'),
    frame: true,
    show: false
  });
  
  // Load the app
  if (process.env.NODE_ENV === 'development' || !app.isPackaged) {
    // Development mode - load from Vite dev server
    mainWindow.loadURL('http://localhost:5173');
    mainWindow.webContents.openDevTools();
  } else {
    // Production mode - load from built files
    mainWindow.loadFile(path.join(__dirname, '..', 'dist', 'index.html'));
  }
  
  // Show window when ready
  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
  });
  
  // Handle window close
  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

/**
 * Application initialization
 */
app.whenReady().then(async () => {
  console.log('JARVIS Desktop starting...');
  
  // Start backend server
  await startBackend();
  
  // Create main window
  createWindow();

  // Initialize system tray
  createTray();
  
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

/**
 * Clean up on quit
 */
app.on('window-all-closed', () => {
  // Kill backend process
  if (backendProcess) {
    console.log('Stopping backend server...');
    backendProcess.kill();
  }
  
  if (process.platform !== 'darwin') {
    app.quit();
  }
});

app.on('will-quit', () => {
  // Final cleanup
  if (backendProcess) {
    backendProcess.kill('SIGTERM');
  }
});

/**
 * IPC Handlers
 */

// Get backend URL
ipcMain.handle('get-backend-url', () => {
  return `http://${BACKEND_HOST}:${BACKEND_PORT}`;
});

// Check backend status
ipcMain.handle('check-backend', async () => {
  try {
    const response = await fetch(`http://${BACKEND_HOST}:${BACKEND_PORT}/status`);
    return response.ok;
  } catch (error) {
    return false;
  }
});

// Show desktop notification
ipcMain.handle('show-notification', (_event, { title, body }) => {
  if (Notification.isSupported()) {
    new Notification({ title: title || 'JARVIS', body: body || '' }).show();
    return true;
  }
  return false;
});

function createTray() {
  const iconPath = path.join(__dirname, '..', 'assets', 'icon.png');
  const icon = nativeImage.createFromPath(iconPath);
  tray = new Tray(icon.isEmpty() ? nativeImage.createEmpty() : icon);
  tray.setToolTip('JARVIS AI Assistant');

  const contextMenu = Menu.buildFromTemplate([
    {
      label: 'Show / Hide JARVIS',
      click: () => {
        if (!mainWindow) return;
        if (mainWindow.isVisible()) mainWindow.hide();
        else mainWindow.show();
      },
    },
    { type: 'separator' },
    {
      label: 'Quit JARVIS',
      click: () => {
        app.quit();
      },
    },
  ]);

  tray.setContextMenu(contextMenu);
  tray.on('double-click', () => {
    if (mainWindow) mainWindow.show();
  });
}

console.log('JARVIS Electron main process loaded');
