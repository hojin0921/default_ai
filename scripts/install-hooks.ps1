# Install git hooks + Cursor hook Python command (Windows)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
& python -I (Join-Path $PSScriptRoot "install_hooks.py") @args
exit $LASTEXITCODE
