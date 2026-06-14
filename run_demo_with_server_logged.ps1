# Demo script for assignment_6 that starts the MCP server in a new PowerShell window
# and logs the server output to state/runs/mcp_server.log.

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$logDir = Join-Path $root "state\runs"
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
$logPath = Join-Path $logDir "mcp_server.log"

$serverExe = Join-Path $root ".venv\Scripts\python.exe"
$serverArgs = '-u mcp_server.py'

Write-Host "Starting MCP server in a new window and logging to $logPath"
$serverProcess = Start-Process -FilePath $serverExe -ArgumentList $serverArgs -WorkingDirectory $root -RedirectStandardOutput $logPath -RedirectStandardError $logPath -PassThru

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

Write-Host "`nMCP server logs are being written to: $logPath"
Write-Host 'Demo complete. If you want, open the result in VS Code:'
Write-Host '  code .\setup.md'