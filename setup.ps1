# SuperStore Management System Setup Script
# Run this script as Administrator to install

$ErrorActionPreference = "Stop"
$AppName = "SuperStore Management System"
$AppDir = "$env:ProgramFiles\SuperStore"
$ExePath = "$AppDir\SuperStore.exe"
$DesktopLink = "$env:USERPROFILE\Desktop\SuperStore.lnk"
$StartMenuLink = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\SuperStore.lnk"
$UninstallKey = "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\SuperStore"

# Check admin
$IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $IsAdmin) {
    Write-Host "Please run this script as Administrator!" -ForegroundColor Red
    Start-Process powershell -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    exit
}

Write-Host "Installing SuperStore Management System..." -ForegroundColor Green

# Create app directory
if (Test-Path $AppDir) {
    Remove-Item -Path $AppDir -Recurse -Force
}
New-Item -ItemType Directory -Path $AppDir -Force | Out-Null

# Copy files from dist folder
$SourceDir = Join-Path $PSScriptRoot "dist\SuperStore"
if (-not (Test-Path $SourceDir)) {
    # Try relative to script
    $SourceDir = Join-Path (Split-Path $PSScriptRoot -Parent) "dist\SuperStore"
}
Write-Host "Copying files from $SourceDir..." -ForegroundColor Yellow
Copy-Item -Path "$SourceDir\*" -Destination $AppDir -Recurse -Force

# Create Desktop shortcut
$WScriptShell = New-Object -ComObject WScript.Shell
$Shortcut = $WScriptShell.CreateShortcut($DesktopLink)
$Shortcut.TargetPath = $ExePath
$Shortcut.WorkingDirectory = $AppDir
$Shortcut.Description = "SuperStore Management System - POS & Inventory"
$Shortcut.Save()
Write-Host "Desktop shortcut created" -ForegroundColor Green

# Create Start Menu shortcut
$Shortcut2 = $WScriptShell.CreateShortcut($StartMenuLink)
$Shortcut2.TargetPath = $ExePath
$Shortcut2.WorkingDirectory = $AppDir
$Shortcut2.Description = "SuperStore Management System - POS & Inventory"
$Shortcut2.Save()
Write-Host "Start Menu shortcut created" -ForegroundColor Green

# Create Uninstall registry entry
$uninstallString = "`"$AppDir\Uninstall.exe`""
$null = New-Item -Path $UninstallKey -Force
Set-ItemProperty -Path $UninstallKey -Name "DisplayName" -Value $AppName
Set-ItemProperty -Path $UninstallKey -Name "DisplayVersion" -Value "1.0.0"
Set-ItemProperty -Path $UninstallKey -Name "Publisher" -Value "Mohammad Shoaib"
Set-ItemProperty -Path $UninstallKey -Name "InstallLocation" -Value $AppDir
Set-ItemProperty -Path $UninstallKey -Name "UninstallString" -Value "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$AppDir\uninstall.ps1`""
Set-ItemProperty -Path $UninstallKey -Name "DisplayIcon" -Value $ExePath
Set-ItemProperty -Path $UninstallKey -Name "NoModify" -Value 1
Set-ItemProperty -Path $UninstallKey -Name "NoRepair" -Value 1

# Copy uninstall script
$UninstallScript = @"
`$AppDir = "$AppDir"
Write-Host "Uninstalling SuperStore Management System..." -ForegroundColor Yellow
Start-Sleep 1
# Kill running instances
Get-Process -Name "SuperStore" -ErrorAction SilentlyContinue | Stop-Process -Force
# Remove shortcuts
Remove-Item "$env:USERPROFILE\Desktop\SuperStore.lnk" -Force -ErrorAction SilentlyContinue
Remove-Item "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\SuperStore.lnk" -Force -ErrorAction SilentlyContinue
# Remove registry key
Remove-Item "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\SuperStore" -Force -ErrorAction SilentlyContinue
# Remove app directory
Remove-Item `$AppDir -Recurse -Force -ErrorAction SilentlyContinue
Write-Host "Uninstall complete" -ForegroundColor Green
Start-Sleep 2
"@
Set-Content -Path "$AppDir\uninstall.ps1" -Value $UninstallScript -Encoding UTF8

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Installation Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  SuperStore Management System" -ForegroundColor White
Write-Host "  Version 1.0.0" -ForegroundColor Gray
Write-Host ""
Write-Host "  Login: admin / admin123" -ForegroundColor Yellow
Write-Host ""
Write-Host "  Double-click the SuperStore icon" -ForegroundColor White
Write-Host "  on your Desktop to launch." -ForegroundColor White
Write-Host ""
Write-Host "  To uninstall, run:" -ForegroundColor Gray
Write-Host "  $AppDir\uninstall.ps1" -ForegroundColor Gray
Write-Host "  (or use Settings > Apps & features)" -ForegroundColor Gray
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan

# Launch the app
Start-Process $ExePath
