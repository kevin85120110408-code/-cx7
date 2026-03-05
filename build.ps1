# =============================================
# 系统优化专家 Pro - 一键重新打包脚本
# =============================================

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

Write-Host ">>> 正在清理旧的构建缓存..." -ForegroundColor Yellow
if (Test-Path "build") { Remove-Item "build" -Recurse -Force }
if (Test-Path "dist") { Remove-Item "dist" -Recurse -Force }
if (Test-Path "SystemOptimizerPro.spec") { Remove-Item "SystemOptimizerPro.spec" -Force }
if (Test-Path "SystemOptimizer.spec") { Remove-Item "SystemOptimizer.spec" -Force }

Write-Host ">>> 开始打包 SystemOptimizerPro.exe ..." -ForegroundColor Cyan

.\venv\Scripts\pyinstaller.exe `
    --onefile `
    --noconsole `
    --add-data "web;web" `
    --name "SystemOptimizerPro" `
    main.py

if ($LASTEXITCODE -eq 0) {
    Write-Host ">>> 打包成功！EXE 文件已生成于 dist\SystemOptimizerPro.exe" -ForegroundColor Green
}
else {
    Write-Host ">>> 打包失败，请检查上方错误信息。" -ForegroundColor Red
}
