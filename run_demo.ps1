# Demo script for assignment_6.
# Start the MCP server first in a separate terminal:
#   cd C:\Users\sai\Desktop\session6\assignment_6
#   .\.venv\Scripts\python.exe -u mcp_server.py

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Write-Host 'Running the agent in mock mode...'
$env:USE_MOCK_LLM = '1'
.\.venv\Scripts\python.exe -u agent6.py "Research FastAPI async SQLAlchemy and create setup.md"

Write-Host '`n=== Generated setup.md ==='
Get-Content .\setup.md

Write-Host '`nDemo complete. Open setup.md in VS Code to inspect the full result.'
Write-Host 'If you want, run: code .\setup.md'