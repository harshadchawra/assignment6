# assignment_6 UI Dashboard

This Streamlit dashboard provides simple controls to start/stop the MCP server and the agent, view logs, and see process status.

Prerequisites
- Install project dependencies (Streamlit and psutil are required). From the project root:

```powershell
cd C:\Users\sai\Desktop\session6\assignment_6
uv sync
# or, if uv is not available
.\.venv\Scripts\python.exe -m pip install streamlit psutil
```

Run the dashboard

```powershell
cd C:\Users\sai\Desktop\session6\assignment_6
streamlit run ui/dashboard.py
```

The dashboard allows:
- Start/Stop MCP server
- Start/Stop agent with a custom query
- Tail server and agent logs (`state/runs/*.log`)

Notes
- The dashboard spawns processes using the project venv Python (`.venv\Scripts\python.exe`) if present.
- Logs are written to `state/runs/server.log` and `state/runs/agent.log`.
- Use caution killing processes; the dashboard attempts graceful termination.
