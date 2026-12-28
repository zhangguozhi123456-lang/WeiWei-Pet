$ErrorActionPreference='Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
$env:PYTHONUTF8='1'
$env:PYINSTALLER_CONFIG_DIR=Join-Path (Get-Location) 'build/pyinstaller'
$python=if($env:WEIWEI_PYTHON){$env:WEIWEI_PYTHON}else{'python'}
if (Test-Path -LiteralPath 'dist/WeiWei-Pet/config') { throw 'Keep user data out of the build folder. Move dist/WeiWei-Pet to a safe location before building.' }
& $python -B scripts/version.py
if($LASTEXITCODE){throw 'Version metadata failed'}
& $python -B -m PyInstaller --noconfirm --workpath build/freezer --distpath dist packaging/app.spec
if($LASTEXITCODE){throw 'PyInstaller failed'}
& $python -B scripts/package.py
if($LASTEXITCODE){throw 'Packaging failed'}
