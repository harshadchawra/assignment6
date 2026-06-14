from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import psutil
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = ROOT / "state" / "runs"
STATE_DIR.mkdir(parents=True, exist_ok=True)

SERVER_PID_FILE = STATE_DIR / "server.pid"
AGENT_PID_FILE = STATE_DIR / "agent.pid"
SERVER_LOG = STATE_DIR / "server.log"
AGENT_LOG = STATE_DIR / "agent.log"

VENV_PY = (ROOT / ".venv" / "Scripts" / "python.exe")
if not VENV_PY.exists():
    VENV_PY = Path(sys.executable)

SERVER_CMD = [str(VENV_PY), "-u", str(ROOT / "mcp_server.py")]
AGENT_CMD_BASE = [str(VENV_PY), "-u", str(ROOT / "agent6.py")]

st.set_page_config(page_title="assignment_6 - Runner UI", layout="wide")
st.title("assignment_6 — Run Control Panel")

col1, col2 = st.columns([1, 2])

with col1:
    st.header("Controls")

    def is_running(pid_file: Path) -> tuple[bool, int | None]:
        try:
            if pid_file.exists():
                pid = int(pid_file.read_text())
                proc = psutil.Process(pid)
                if proc.is_running():
                    return True, pid
        except Exception:
            pass
        return False, None

    def start_process(cmd: list[str], pid_file: Path, log_file: Path) -> int | None:
        if pid_file.exists():
            try:
                existing = int(pid_file.read_text())
                if psutil.pid_exists(existing):
                    return existing
            except Exception:
                pass

        f = open(log_file, "a", encoding="utf-8")
        # Start detached process
        proc = subprocess.Popen(cmd, stdout=f, stderr=f, cwd=str(ROOT))
        pid_file.write_text(str(proc.pid))
        return proc.pid

    def stop_process(pid_file: Path) -> bool:
        try:
            if pid_file.exists():
                pid = int(pid_file.read_text())
                if psutil.pid_exists(pid):
                    p = psutil.Process(pid)
                    p.terminate()
                    try:
                        p.wait(5)
                    except psutil.TimeoutExpired:
                        p.kill()
                pid_file.unlink(missing_ok=True)
            return True
        except Exception:
            return False

    server_running, server_pid = is_running(SERVER_PID_FILE)
    st.subheader("MCP Server")
    st.write("Status:", "Running (pid=%s)" % server_pid if server_running else "Stopped")
    if st.button("Start MCP Server"):
        pid = start_process(SERVER_CMD, SERVER_PID_FILE, SERVER_LOG)
        st.experimental_rerun()
    if st.button("Stop MCP Server"):
        stop_process(SERVER_PID_FILE)
        st.experimental_rerun()

    st.markdown("---")

    agent_running, agent_pid = is_running(AGENT_PID_FILE)
    st.subheader("Agent")
    st.write("Status:", "Running (pid=%s)" % agent_pid if agent_running else "Stopped")

    agent_query = st.text_input("Agent query", value="Research FastAPI async SQLAlchemy and create setup.md")
    if st.button("Start Agent"):
        cmd = AGENT_CMD_BASE + [agent_query]
        pid = start_process(cmd, AGENT_PID_FILE, AGENT_LOG)
        st.experimental_rerun()

    if st.button("Stop Agent"):
        stop_process(AGENT_PID_FILE)
        st.experimental_rerun()

    st.markdown("---")
    st.subheader("Quick Commands")
    st.code("uv sync")
    st.code("uv run mcp_server.py")
    st.code("uv run agent6.py \"Your query\"")

with col2:
    st.header("Logs")

    tail_lines = st.slider("Tail lines", min_value=20, max_value=200, value=100)

    st.subheader("MCP Server Log")
    if SERVER_LOG.exists():
        text = SERVER_LOG.read_text(encoding="utf-8")
        st.text_area("server_log", value="\n".join(text.splitlines()[-tail_lines:]), height=300)
    else:
        st.write("No server log yet")

    st.subheader("Agent Log")
    if AGENT_LOG.exists():
        text = AGENT_LOG.read_text(encoding="utf-8")
        st.text_area("agent_log", value="\n".join(text.splitlines()[-tail_lines:]), height=300)
    else:
        st.write("No agent log yet")

    st.subheader("Process Status")
    procs = []
    for p in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            cmdline = " ".join(p.info.get("cmdline") or [])
        except Exception:
            cmdline = ""
        if "mcp_server.py" in cmdline or "agent6.py" in cmdline:
            procs.append((p.pid, p.info.get("name"), cmdline))
    if procs:
        for pid, name, cmdline in procs:
            st.write(f"PID={pid} Name={name} CMD={cmdline}")
    else:
        st.write("No server/agent processes found")

st.sidebar.header("Status")
st.sidebar.write("Project: ", ROOT.name)
st.sidebar.write("Python: ", VENV_PY)
st.sidebar.write("Server PID file: ", str(SERVER_PID_FILE))
st.sidebar.write("Agent PID file: ", str(AGENT_PID_FILE))
