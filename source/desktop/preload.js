const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('desktop', {
  me: () => ipcRenderer.invoke('steam:me'),
  join: code => ipcRenderer.invoke('steam:join', code),
  members: () => ipcRenderer.invoke('steam:members'),
  leave: () => ipcRenderer.invoke('steam:leave'),
  send: text => ipcRenderer.send('steam:send', text),
  onPacket: fn => ipcRenderer.on('steam:packet', (_e, from, text) => fn(from, text)),
  fullscreen: () => ipcRenderer.send('app:fullscreen'),
  quit: () => ipcRenderer.send('app:quit')
});
