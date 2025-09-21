#!/usr/bin/env python3
import os, sys, json, subprocess, signal, time, threading, pwd
from pathlib import Path

# ---------- User / Paths ----------
def get_target_user():
    sudo_user = os.getenv("SUDO_USER")
    if sudo_user:
        return sudo_user
    return os.getenv("USER")

def get_home(user):
    return Path(pwd.getpwnam(user).pw_dir)

TARGET_USER = get_target_user()
HOMEDIR = get_home(TARGET_USER)

BASEDIR = HOMEDIR / ".keepit"
CONFIG = BASEDIR / "config.json"
LOGDIR  = BASEDIR / "logs"
PIDDIR  = BASEDIR / "pids"
SYSTEMD_PATH = "/etc/systemd/system/keepit.service"

# ---------- Helpers ----------
def init_dirs():
    LOGDIR.mkdir(parents=True, exist_ok=True)
    PIDDIR.mkdir(parents=True, exist_ok=True)

def load_config():
    if not CONFIG.exists():
        return {}
    return json.loads(CONFIG.read_text())

def save_config(cfg):
    CONFIG.write_text(json.dumps(cfg, indent=2))

# ---------- Process Runner ----------
def run_process(name, info):
    cmd = info["cmd"]
    cwd = info.get("cwd", str(HOMEDIR))
    delay = info.get("restart_delay", 1)
    env = os.environ.copy()
    env.update(info.get("env", {}))

    logfile = open(LOGDIR / f"{name}.log", "a")

    while True:
        print(f"[keepit] starting {name} in {cwd}: {cmd}")
        p = subprocess.Popen(
            cmd, cwd=cwd, shell=True,
            stdout=logfile, stderr=logfile,
            preexec_fn=os.setsid, env=env
        )
        (PIDDIR / f"{name}.pid").write_text(str(p.pid))

        ret = p.wait()
        print(f"[keepit] {name} exited with code {ret}, restarting in {delay}s...")
        time.sleep(delay)

# ---------- Commands ----------
def start():
    cfg = load_config()
    if not cfg:
        print("No processes defined. Use `keepit add <name> <cmd>` first.")
        sys.exit(1)

    for name, info in cfg.items():
        t = threading.Thread(target=run_process, args=(name, info), daemon=True)
        t.start()
    while True:
        time.sleep(1)

def stop():
    for pidfile in PIDDIR.glob("*.pid"):
        pid = int(pidfile.read_text())
        try:
            os.killpg(pid, signal.SIGTERM)
            print(f"Stopped {pidfile.stem}")
        except ProcessLookupError:
            print(f"{pidfile.stem} already stopped")
        pidfile.unlink()

def status():
    for pidfile in PIDDIR.glob("*.pid"):
        pid = int(pidfile.read_text())
        alive = "running" if Path(f"/proc/{pid}").exists() else "stopped"
        print(f"{pidfile.stem}: {alive} (pid {pid})")

def add(name, cmd):
    cfg = load_config()
    if name in cfg:
        print(f"[keepit] process '{name}' already exists in config.")
        sys.exit(1)

    env_copy = dict(os.environ)  # snapshot current env
    cfg[name] = {
        "cmd": cmd,
        "cwd": str(Path.cwd()),
        "restart_delay": 1,
        "env": env_copy
    }
    save_config(cfg)
    print(f"[keepit] added process '{name}' with cwd={Path.cwd()}")

def remove(name):
    cfg = load_config()
    if name not in cfg:
        print(f"[keepit] no such process '{name}'.")
        sys.exit(1)
    del cfg[name]
    save_config(cfg)
    print(f"[keepit] removed process '{name}'")

def check_root():
    if os.geteuid() != 0:
        print("This command must be run as root (use sudo).")
        sys.exit(1)

def startup():
    check_root()
    service_content = f"""[Unit]
Description=KeepIt process manager
After=network.target

[Service]
ExecStart=/usr/bin/keepit start
ExecStop=/usr/bin/keepit stop
Restart=always
User={TARGET_USER}
WorkingDirectory={HOMEDIR}

[Install]
WantedBy=multi-user.target
"""
    Path(SYSTEMD_PATH).write_text(service_content)
    subprocess.run(["systemctl", "daemon-reload"])
    subprocess.run(["systemctl", "enable", "--now", "keepit"])
    print(f"[keepit] Service installed and started for user {TARGET_USER}.")

def unstartup():
    check_root()
    subprocess.run(["systemctl", "disable", "--now", "keepit"])
    if Path(SYSTEMD_PATH).exists():
        Path(SYSTEMD_PATH).unlink()
        print("[keepit] Service removed.")
    subprocess.run(["systemctl", "daemon-reload"])

def usage():
    print("Usage: keepit [start|stop|status|add|remove|startup|unstartup]")

# ---------- Main ----------
if __name__ == "__main__":
    init_dirs()
    if len(sys.argv) < 2:
        usage()
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "start": start()
    elif cmd == "stop": stop()
    elif cmd == "status": status()
    elif cmd == "add" and len(sys.argv) >= 4:
        name, command = sys.argv[2], " ".join(sys.argv[3:])
        add(name, command)
    elif cmd == "remove" and len(sys.argv) == 3:
        remove(sys.argv[2])
    elif cmd == "startup": startup()
    elif cmd == "unstartup": unstartup()
    else: usage()
