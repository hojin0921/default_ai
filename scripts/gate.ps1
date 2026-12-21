# Phase gate CLI (Windows PowerShell)
$ErrorActionPreference = "Stop"
& python -I (Join-Path $PSScriptRoot "_gate_cli.py") @args
exit $LASTEXITCODE
