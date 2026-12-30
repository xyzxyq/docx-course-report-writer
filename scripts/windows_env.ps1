# Use an isolated DueDone environment in this PowerShell session only.
param(
    [string]$Venv,
    [string]$PythonPath,
    [switch]$Install,
    [ValidateSet('docx','latex','typst','all')][string]$Format,
    [ValidateSet('auto','word','wps','libreoffice')][string]$Office = 'auto',
    [switch]$AllowSystemInstall
)
if (-not $Venv) {
    $codexRoot = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
    $Venv = Join-Path $codexRoot 'venvs/duedone'
}
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = "1"
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)

function Find-DueDonePython {
    $candidates = @($PythonPath)
    if (-not $PythonPath) {
        $candidates += @($env:PYTHON, "$env:VIRTUAL_ENV\Scripts\python.exe")
        $candidates += @(Get-Command py.exe, python.exe, python3.exe -All -CommandType Application -ErrorAction SilentlyContinue |
            Select-Object -ExpandProperty Source)
        $candidates += @(Get-ChildItem -Path "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue |
            Sort-Object FullName -Descending | Select-Object -ExpandProperty FullName)
        $candidates += "$HOME\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
    }
    foreach ($candidate in $candidates) {
        if (-not $candidate -or $candidate -match '\\WindowsApps\\python3?\.exe$' -or
                -not (Test-Path -LiteralPath $candidate -PathType Leaf)) { continue }
        $options = @()
        if ((Split-Path -Leaf $candidate) -eq 'py.exe') { $options += '-3' }
        try {
            $path = & $candidate @options -c 'import sys,venv; assert sys.version_info >= (3,10); print(sys.executable)' 2>$null
            if ($LASTEXITCODE -eq 0 -and $path -and (Test-Path -LiteralPath $path -PathType Leaf)) { return $path }
        } catch { continue }
    }
    if ($Install -and -not $PythonPath -and (Get-Command winget.exe -ErrorAction SilentlyContinue)) {
        & winget.exe install --id Python.Python.3.12 --exact --source winget --scope user --silent --disable-interactivity | Out-Host
        if ($LASTEXITCODE -eq 0) {
            $Install = $false
            return Find-DueDonePython
        }
    }
    throw 'Python 3.10+ with venv was not found. Supply -PythonPath with a working python.exe.'
}

$pythonExe = Join-Path $Venv "Scripts\python.exe"
if (($Format -or $AllowSystemInstall) -and -not $Install) { throw 'Use -Install with -Format or -AllowSystemInstall.' }
if (-not $Install -and -not (Test-Path -LiteralPath $pythonExe -PathType Leaf)) {
    throw "Missing $pythonExe. Use -Install to create it, or supply -Venv."
}
$otherDirs = @("$env:LOCALAPPDATA\Microsoft\WinGet\Links", "$HOME\.cargo\bin",
               "$env:LOCALAPPDATA\Programs\MiKTeX\miktex\bin\x64", "$env:ProgramFiles\MiKTeX\miktex\bin\x64",
               "$env:APPDATA\TinyTeX\bin\windows")
$otherDirs += @(Get-ChildItem "$env:SystemDrive\texlive\*\bin\windows" -Directory -ErrorAction SilentlyContinue |
    Sort-Object FullName -Descending | Select-Object -ExpandProperty FullName)
$env:Path = (@($env:Path -split ';') + @($otherDirs | Where-Object {
    Test-Path -LiteralPath $_ -PathType Container
}) | Select-Object -Unique) -join ';'
if ($Install) {
    $base = if (Test-Path -LiteralPath $pythonExe -PathType Leaf) { $pythonExe } else { Find-DueDonePython }
    $options = @('--venv', $Venv, '--office', $Office.ToLowerInvariant())
    if ($Format) { $options += @('--format', $Format.ToLowerInvariant()) }
    if ($AllowSystemInstall) { $options += '--allow-system-install' }
    & $base -X utf8 (Join-Path $PSScriptRoot 'bootstrap.py') @options
    if ($LASTEXITCODE -ne 0) { throw 'DueDone setup incomplete. See the affected component above and retry -Install.' }
}
& $pythonExe -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) and sys.prefix != sys.base_prefix else 1)'
if ($LASTEXITCODE -ne 0) { throw 'Invalid virtual environment. Use -Install with a fresh -Venv directory.' }
# LibreOffice bundles its own python.exe. Always prefer the virtual environment.
$toolDirs = & $pythonExe -X utf8 (Join-Path $PSScriptRoot 'portable_tools.py')
$env:Path = (@($toolDirs) + ($env:Path -split ';') | Select-Object -Unique) -join ';'
$env:PYTHON = (Resolve-Path -LiteralPath $pythonExe).Path
$fontDir = Join-Path $Venv 'fonts\noto-sc'
if (Test-Path -LiteralPath $fontDir -PathType Container) {
    $env:TYPST_FONT_PATHS = (@($env:TYPST_FONT_PATHS -split ';') + (Resolve-Path -LiteralPath $fontDir).Path |
        Where-Object { $_ } | Select-Object -Unique) -join ';'
}
