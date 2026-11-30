# 바탕화면 바로가기 — 대표가 자주 여는 창을 바탕화면에 둔다(이미 있으면 그대로 둔다).
# daily_run.bat·vod_run.bat 이 매번 부른다. 바탕화면 위치(원드라이브로 옮겨진 경우 포함)는 Windows 에서 직접 받는다.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$desk = [Environment]::GetFolderPath('Desktop')
if (-not $desk -or -not (Test-Path $desk)) { Write-Output "바탕화면 위치를 찾지 못해 바로가기를 만들지 않았습니다."; exit 0 }
$items = @(
  @{ Name = '텔레그램 채널 고르기'; Target = 'tg_pick.bat' }
)
$sh = New-Object -ComObject WScript.Shell
foreach ($it in $items) {
  $lnk = Join-Path $desk ($it.Name + '.lnk')
  $tgt = Join-Path $here $it.Target
  if ((Test-Path $lnk) -or -not (Test-Path $tgt)) { continue }
  $s = $sh.CreateShortcut($lnk)
  $s.TargetPath = $tgt
  $s.WorkingDirectory = $here
  $s.Save()
  Write-Output ("바탕화면 바로가기 생성: " + $it.Name)
}
