# Install git hooks + Cursor hook Python command (Windows)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
# Prefer the py launcher when "py -3" actually runs Python 3 (same probe as the .cmd);
# fall back to python.
$usePy = $false
try { & py -3 -c "" 2>$null; $usePy = ($LASTEXITCODE -eq 0) } catch { $usePy = $false }
if ($usePy) {
    & py -3 -I (Join-Path $PSScriptRoot "install_hooks.py") @args
} else {
    & python -I (Join-Path $PSScriptRoot "install_hooks.py") @args
}
exit $LASTEXITCODE
