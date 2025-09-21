# keepit 🛠️

A lightweight **process manager** for Linux — like a mini-pm2 — written in Python.  
Designed to keep your custom commands (SSH tunnels, bots, apps, …) always alive with auto-respawn.

---

## ✨ Features
- Run & monitor multiple processes defined in `~/.keepit/config.json`
- Auto-respawn on crash (`restart_delay` per process, default 1s)
- Stores working directory (`cwd`) and full environment (`env`) for each process  
  → works seamlessly with **Python venv** and **Node.js nvm**
- Simple logging (`~/.keepit/logs/<name>.log`)
- PID management (`~/.keepit/pids/<name>.pid`)
- Easy integration with `systemd` for auto-start at boot
- Tiny & dependency-free — only needs Python 3

---

## 📦 Installation
Clone the repo and place `keepit` in your `$PATH`:

```bash
git clone git@github.com:masoud92m/keepit.git
cd keepit
sudo cp keepit /usr/bin/keepit
sudo chmod +x /usr/bin/keepit
```

---

## ⚙️ Usage

### Add a new process
When you add, it stores:
- the command
- current working directory
- full environment variables (so venv/nvm work!)

```bash
keepit add tunnel1080 "ssh user@ip -D 1080 -N"
```

### Remove a process
```bash
keepit remove tunnel1080
```

### Start / Stop / Status
```bash
keepit start      # start all processes
keepit stop       # stop all processes
keepit status     # check status of all processes
```

### Auto-start with systemd
Install systemd service (requires sudo):

```bash
sudo keepit startup
```

Remove it later:

```bash
sudo keepit unstartup
```

---

## 📂 Directory Structure
```
~/.keepit/
  ├── config.json   # processes config
  ├── logs/         # per-process log files
  └── pids/         # per-process pid files
```

Example `config.json`:

```json
{
  "tunnel1080": {
    "cmd": "ssh user@ip -D 1080 -N",
    "cwd": "/home/user",
    "restart_delay": 1,
    "env": {
      "PATH": "/home/user/.nvm/versions/node/v20.3.1/bin:/usr/bin:...",
      "NVM_BIN": "/home/user/.nvm/versions/node/v20.3.1/bin",
      "VIRTUAL_ENV": "/home/user/project/venv"
    }
  }
}
```

---

## 🚀 Why keepit?
- Tired of writing custom `systemd` units or screen/tmux sessions?  
- Need a simple, JSON-based config to manage your scripts?  
- Want something **lighter than pm2** but still reliable?  

👉 That’s exactly why `keepit` exists.  

---

## 📜 License
MIT License © 2025 [Masoud MI](https://github.com/masoud92m)
