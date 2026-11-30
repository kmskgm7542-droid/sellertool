# 멈춘 텔레그램 수집기 정리 — 예약 실행 중 입력을 기다리며 멈춘 tg_collect.py(3시간 넘게 실행 중)를 끝낸다.
# 11/27 채널 이름 변경으로 일일 실행이 번호 입력을 기다리며 멈춘 일 이후 추가. vod_run·daily_run 이 부른다.
# 수집기를 끝내면 멈춰 있던 daily_run.bat 은 다음 단계로 넘어가 끝까지 돈다.
$cut = (Get-Date).AddHours(-3)
$ps = Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -like '*tg_collect.py*' -and $_.CreationDate -lt $cut }
foreach ($p in $ps) {
  Write-Output ("멈춘 텔레그램 수집기 정리: pid " + $p.ProcessId + " (시작 " + $p.CreationDate.ToString('MM-dd HH:mm') + ")")
  Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
}
