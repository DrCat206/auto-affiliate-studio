$ErrorActionPreference = "Stop"

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $PythonExe)) {
    $PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
}

# 1. Tạo launcher chạy ẩn bot Telegram trong thư mục Startup của user (không cần quyền Admin)
$StartupDir = [Environment]::GetFolderPath("Startup")
$BotVbs = Join-Path $StartupDir "AutoAffiliate_TelegramBot.vbs"
$VbsContent = @"
Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "$ProjectRoot"
WshShell.Run """$PythonExe"" -m studio.pipeline run-bot", 0, False
"@
Set-Content -Path $BotVbs -Value $VbsContent -Encoding ASCII

# 2. Cài lịch chạy tự động lúc 19:00 hằng ngày cho user hiện tại (không cần quyền Admin)
$AutoCmd = "`"$PythonExe`" -m studio.pipeline autopilot"
$AutoAction = New-ScheduledTaskAction -Execute $PythonExe -Argument "-m studio.pipeline autopilot" -WorkingDirectory $ProjectRoot
$TriggerEvening = New-ScheduledTaskTrigger -Daily -At "19:00"
$AutoSettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
Register-ScheduledTask -TaskName "AutoAffiliate_DailyAutopilot" -Action $AutoAction -Trigger $TriggerEvening -Settings $AutoSettings -Description "Tự động tạo bài + ảnh và gửi Telegram duyệt lúc 19:00 hằng ngày" -Force | Out-Null

Write-Output "✅ Đã cài đặt lịch tự động 100% trên Windows:"
Write-Output "   - Startup launcher: $BotVbs (tự bật bot Telegram chạy ẩn mỗi khi mở máy)"
Write-Output "   - Task Scheduler: AutoAffiliate_DailyAutopilot (tự tạo bài & gửi Telegram lúc 19:00 hằng ngày)"
