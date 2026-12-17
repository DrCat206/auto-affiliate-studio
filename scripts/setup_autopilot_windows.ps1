$ErrorActionPreference = "Stop"

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $PythonExe)) {
    $PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
}

# 1. Tự chạy Telegram Bot chạy ẩn mỗi khi mở máy Windows
$BotAction = New-ScheduledTaskAction -Execute $PythonExe -Argument "-m studio.pipeline run-bot" -WorkingDirectory $ProjectRoot
$BotTrigger = New-ScheduledTaskTrigger -AtLogOn
$BotSettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName "AutoAffiliate_TelegramBot" -Action $BotAction -Trigger $BotTrigger -Settings $BotSettings -Description "Tự chạy bot duyệt 1 chạm Telegram khi mở máy" -Force | Out-Null

# 2. Tự động tạo bài + thiết kế ảnh & bắn sang Telegram lúc 19:00 hằng ngày (tần suất vàng, tránh lặp nội dung)
$AutoAction = New-ScheduledTaskAction -Execute $PythonExe -Argument "-m studio.pipeline autopilot" -WorkingDirectory $ProjectRoot
$TriggerEvening = New-ScheduledTaskTrigger -Daily -At "19:00"
$AutoSettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
Register-ScheduledTask -TaskName "AutoAffiliate_DailyAutopilot" -Action $AutoAction -Trigger $TriggerEvening -Settings $AutoSettings -Description "Tự động tạo bài + ảnh và gửi Telegram duyệt lúc 19:00 hằng ngày" -Force | Out-Null

Write-Output "✅ Đã cài đặt lịch tự động 100% trên Windows:"
Write-Output "   - AutoAffiliate_TelegramBot: tự bật chạy ẩn mỗi khi mở máy"
Write-Output "   - AutoAffiliate_DailyAutopilot: tự tạo bài & gửi Telegram lúc 19:00 hằng ngày"
