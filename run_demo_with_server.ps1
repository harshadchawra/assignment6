# Demo script for assignment_6 that starts the MCP server in a new PowerShell window
# and then runs the agent in this terminal.

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$serverCommand = 'cd "C:\Users\sai\Desktop\session6\assignment_6"; .\.venv\Scripts\python.exe -u mcp_server.py'
$serverProcess = Start-Process powershell -ArgumentList "-NoExit", "-Command $serverCommand" -PassThru

Write-Host 'Started MCP server in a new window.'
Write-Host 'Waiting for the MCP server process to appear...'
$serverReady = $false
for ($i = 0; $i -lt 15; $i++) {
    $mcp = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like '*mcp_server.py*' }
    if ($mcp) {
        $serverReady = $true
        break
    }
    Start-Sleep -Seconds 1
}

if ($serverReady) {
    Write-Host 'MCP server process detected. Running the agent now...'
} else {
    Write-Warning 'Could not detect the MCP server process after waiting. Running the agent anyway.'
}

Write-Host 'Running the agent in mock mode in this window...'
$env:USE_MOCK_LLM = '1'
.\.venv\Scripts\python.exe -u agent6.py "Research FastAPI async SQLAlchemy and create setup.md"

Write-Host '`n=== Generated setup.md ==='
Get-Content .\setup.md

Write-Host '`nDemo complete. If you want, open the result in VS Code:'
Write-Host '  code .\setup.md'