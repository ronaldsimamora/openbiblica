<#
.SYNOPSIS
    Create a ready-to-use Odoo 20 database with Openbiblica and every bible / dictionary of data/.

.DESCRIPTION
    Run in PowerShell **as Administrator** (the Odoo service keeps its filestore in the
    LocalSystem profile, which only administrators can write to).

        powershell -ExecutionPolicy Bypass -File create_ready_db.ps1
        powershell -ExecutionPolicy Bypass -File create_ready_db.ps1 -DbName openbiblica -Language en_US

    Steps: check prerequisites -> db init (asks the admin password) -> install openbiblica
    -> load all bibles, dictionaries and word frequencies (scripts/load_all_data.py).
#>
param(
    [string]$DbName = 'openbiblica',
    [string]$Language = 'id_ID',
    [string]$Country = 'ID',
    [string]$AdminLogin = 'admin',
    [string]$OdooDir = 'C:\Program Files\Odoo 20.0.20261026'
)
$ErrorActionPreference = 'Stop'
$OutputEncoding = New-Object System.Text.UTF8Encoding $false   # text piped to python stays UTF-8

$python = Join-Path $OdooDir 'python\python.exe'
$odooBin = Join-Path $OdooDir 'server\odoo-bin'
$config = Join-Path $OdooDir 'server\odoo.conf'
# Same data dir as the "odoo-server-20.0" service (runs as LocalSystem, no data_dir in odoo.conf)
$dataDir = 'C:\Windows\system32\config\systemprofile\AppData\Local\OpenERP S.A.\Odoo'
$loader = Join-Path $PSScriptRoot 'load_all_data.py'
$log = Join-Path $env:TEMP "openbiblica_$DbName.log"

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) { throw 'Run this script in PowerShell opened with "Run as administrator".' }

& $python -c "import transliterate" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host 'Installing the transliterate package into Odoo''s Python...'
    & $python -m pip install --no-user transliterate
    if ($LASTEXITCODE -ne 0) { throw 'pip install transliterate failed.' }
}

$secure = Read-Host "Password for the '$AdminLogin' user of the new database" -AsSecureString
$password = [Runtime.InteropServices.Marshal]::PtrToStringBSTR(
    [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
if (-not $password) { throw 'An admin password is required.' }

Write-Host "1/3 Creating database '$DbName' ($Language, $Country)..."
# no --password on the command line (visible in the process list): set it right after, via the environment
& $python $odooBin db -c $config -D $dataDir init --language $Language --country $Country `
    --username $AdminLogin $DbName
if ($LASTEXITCODE -ne 0) { throw "Database creation failed (does '$DbName' already exist?)." }
$env:OPENBIBLICA_ADMIN_PASSWORD = $password
$password = $null
try {
    "import os; u = env['res.users'].search([('login', '=', '$AdminLogin')], limit=1); u.password = os.environ['OPENBIBLICA_ADMIN_PASSWORD']; env.cr.commit(); print('ADMIN PASSWORD SET')" |
        & $python $odooBin shell -c $config -D $dataDir -d $DbName --no-http --logfile $log
    if ($LASTEXITCODE -ne 0) { throw "Setting the admin password failed, see $log" }
} finally {
    Remove-Item Env:\OPENBIBLICA_ADMIN_PASSWORD -ErrorAction SilentlyContinue
}

Write-Host '2/3 Installing Openbiblica (website, portal)...'
& $python $odooBin -c $config -D $dataDir -d $DbName -i openbiblica_odoo --stop-after-init --logfile $log
if ($LASTEXITCODE -ne 0) { throw "Module installation failed, see $log" }

Write-Host '3/3 Loading bibles, dictionaries and word frequencies (takes a while)...'
Get-Content -Raw $loader | & $python $odooBin shell -c $config -D $dataDir -d $DbName --no-http --logfile $log
if ($LASTEXITCODE -ne 0) { throw "Data loading failed, see $log" }

Write-Host ''
Write-Host "Done. Open http://localhost:8069/web?db=$DbName and log in as '$AdminLogin'."
