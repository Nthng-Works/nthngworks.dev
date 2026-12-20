param([string]$Message = 'Update nthngworks website and monitoring')
$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    if ((git branch --show-current) -ne 'main') { throw 'Publish from main only.' }
    python tests/check.py
    if ($LASTEXITCODE -ne 0) { throw 'Source checks failed.' }
    node --check site/app.js
    if ($LASTEXITCODE -ne 0) { throw 'JavaScript check failed.' }
    git add --all
    if ($LASTEXITCODE -ne 0) { throw 'Could not stage source.' }
    git diff --cached --quiet
    if ($LASTEXITCODE -eq 1) {
        git commit -m $Message
        if ($LASTEXITCODE -ne 0) { throw 'Commit failed.' }
    }
    git push origin main
    if ($LASTEXITCODE -ne 0) { throw 'Push failed. Nothing was deployed to the VPS.' }
    Write-Output 'Pushed to GitHub. The VPS checks main every minute and deploys after validation.'
} finally { Pop-Location }
