---
name: secure-electron-apps
description: "Use this when building or reviewing an Electron desktop app. Covers contextIsolation, nodeIntegration off, sandbox, a minimal preload bridge with contextBridge, validating IPC senders, blocking navigation and new windows, shell.openExternal URL checks, CSP, and fuses."
metadata:
  version: "1.0.1"
  tags: "electron, desktop-app, contextisolation, preload, ipc, sandbox, openexternal"
  example-task: "Our Electron app renders remote markdown with nodeIntegration: true; a crafted link ran code on a user's machine. Harden it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Secure electron apps

## Decision table

| Situation | Do |
| --- | --- |
| BrowserWindow defaults | contextIsolation true, nodeIntegration false, sandbox true (defaults since Electron 20 for sandbox) |
| Renderer needs native features | expose narrow functions via contextBridge, not ipcRenderer itself |
| ipcMain handlers | check event.senderFrame.url origin and validate arguments |
| Links | setWindowOpenHandler deny + openExternal only for https URLs on an allow-list; will-navigate preventDefault |

## Commands and code

```javascript
contextBridge.exposeInMainWorld('api', { saveNote: (t) => ipcRenderer.invoke('note:save', String(t)) });
ipcMain.handle('note:save', (e, t) => { if (new URL(e.senderFrame.url).origin !== 'app://main') throw new Error('bad sender'); /* ... */ });  // allow-list exact origins
win.webContents.setWindowOpenHandler(({ url }) => { if (isAllowed(url)) shell.openExternal(url); return { action: 'deny' }; });
win.webContents.on('will-navigate', (e) => e.preventDefault());
```

## Pitfalls

- shell.openExternal with file:// or custom protocol URLs can execute programs; allow only https.
- Exposing ipcRenderer.send through the bridge gives the renderer every channel.
- Loading remote content into a privileged window is the main risk; keep remote content in a sandboxed view.
- Disable RunAsNode and enable cookie encryption via @electron/fuses for packaged apps.
