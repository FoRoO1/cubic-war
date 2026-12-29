const { app, BrowserWindow, ipcMain, Menu } = require('electron');
const fs = require('fs');
const path = require('path');

// 480 is Valve's public test app. Put your own App ID in appid.txt before release.
const APP_ID = Number(fs.readFileSync(path.join(__dirname, 'appid.txt'), 'utf8').trim()) || 480;

let sw = null, steam = null, lobby = null, win = null;
try {
  sw = require('steamworks.js');
  // Relaunches through Steam if the exe was started directly.
  if (app.isPackaged && APP_ID !== 480 && sw.restartAppIfNecessary(APP_ID)) app.exit(0);
  steam = sw.init(APP_ID);
  sw.electronEnableSteamOverlay();
} catch (e) {
  console.warn('Steam is not available, parties are off:', e.message);
  steam = null;
}

const members = () => (lobby ? lobby.getMembers().map(m => String(m.steamId64)) : []);
const leave = () => { if (lobby) { try { lobby.leave(); } catch {} lobby = null; } };

ipcMain.handle('steam:me', () => steam && {
  id: String(steam.localplayer.getSteamId().steamId64),
  name: steam.localplayer.getName()
});
ipcMain.handle('steam:join', async (_e, code) => {
  if (!steam || !/^party-[a-z]{4}$/.test(code)) throw new Error('unavailable');
  leave();
  const found = (await steam.matchmaking.getLobbies()).find(l => l.getData('code') === code);
  if (found) lobby = await found.join();
  else {
    lobby = await steam.matchmaking.createLobby(2 /* public */, 4);
    lobby.setData('code', code);
  }
});
ipcMain.handle('steam:members', members);
ipcMain.handle('steam:leave', leave);
ipcMain.on('steam:send', (_e, text) => {
  if (!steam || !lobby || typeof text !== 'string') return;
  const me = String(steam.localplayer.getSteamId().steamId64);
  const data = Buffer.from(text);
  for (const id of members()) if (id !== me) steam.networking.sendP2PPacket(BigInt(id), 2 /* reliable */, data);
});

ipcMain.on('app:fullscreen', () => win && win.setFullScreen(!win.isFullScreen()));
ipcMain.on('app:quit', () => app.quit());

function pump() {
  if (!steam) return;
  let size;
  while ((size = steam.networking.isP2PPacketAvailable()) > 0) {
    const packet = steam.networking.readP2PPacket(size);
    const from = String(packet.steamId.steamId64);
    if (win && members().includes(from)) win.webContents.send('steam:packet', from, packet.data.toString());
  }
}

app.whenReady().then(() => {
  Menu.setApplicationMenu(null);
  win = new BrowserWindow({
    width: 1280, height: 720, fullscreen: true, backgroundColor: '#0d1626', title: 'Cubic War',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true, nodeIntegration: false,
      backgroundThrottling: false // keeps a party host running while alt-tabbed
    }
  });
  win.loadFile(path.join(__dirname, 'game', 'index.html'));
  win.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  win.webContents.on('will-navigate', e => e.preventDefault());
  win.webContents.on('before-input-event', (e, input) => {
    if (input.type === 'keyDown' && input.key === 'F11') win.setFullScreen(!win.isFullScreen());
  });
  if (steam) {
    steam.callback.register(sw.SteamCallback.P2PSessionRequest, ({ remote }) => {
      if (members().includes(String(remote))) steam.networking.acceptP2PSession(remote);
    });
    setInterval(pump, 15);
  }
});
app.on('window-all-closed', () => { leave(); app.quit(); });
