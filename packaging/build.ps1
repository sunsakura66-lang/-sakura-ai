# Run with PowerShell 7 from a clean checkout after installing the project and PyInstaller.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Join-Path $PSScriptRoot '..')

$compiler = @(
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $compiler) { $compiler = (Get-Command ISCC.exe -ErrorAction Stop).Source }

$icon = (Resolve-Path packaging/sakura.ico).Path
$web = (Resolve-Path sakura/web).Path
python -m PyInstaller --noconfirm --clean --onedir --noupx --console --name SakuraAI `
    --paths . --specpath build --icon $icon --add-data "${web}:sakura/web" `
    --recursive-copy-metadata sakura-chat-bridge --hidden-import discord `
    --hidden-import aiohttp --hidden-import dotenv packaging/launcher.py

# Preserve the Python license alongside the Python runtime and dependency licenses.
$license = python -c "import sys, pathlib; print(pathlib.Path(sys.base_prefix) / 'LICENSE.txt')"
Copy-Item -LiteralPath $license -Destination dist/SakuraAI/PYTHON-LICENSE.txt
& $compiler '/Qp' 'packaging/sakura.iss'
$installer = Get-Item 'dist/Sakura-AI-Setup-0.2.0.exe'
$hash = (Get-FileHash -LiteralPath $installer.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  $($installer.Name)" | Set-Content dist/SHA256SUMS.txt -Encoding ascii
