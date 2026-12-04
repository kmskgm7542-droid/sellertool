# 바탕화면 바로가기 — 대표가 자주 여는 창을 바탕화면에 둔다.
# daily_run.bat·vod_run.bat 이 매번 부르지만, 한 번 만든 바로가기는 다시 만들지 않는다
# (12/4 대표: 지운 '텔레그램 채널 고르기'가 아침마다 다시 생긴다 → data\shortcuts_made.txt 에 기록해 두고 건너뜀).
# 다시 필요하면 data\shortcuts_made.txt 에서 그 줄을 지우거나 tg_pick.bat 을 직접 실행하면 된다.
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$desk = [Environment]::GetFolderPath('Desktop')
if (-not $desk -or -not (Test-Path $desk)) { Write-Output "바탕화면 위치를 찾지 못해 바로가기를 만들지 않았습니다."; exit 0 }
$data = Join-Path $here 'data'
if (-not (Test-Path $data)) { New-Item -ItemType Directory -Path $data | Out-Null }
$made = Join-Path $data 'shortcuts_made.txt'
$done = @()
if (Test-Path $made) { $done = Get-Content $made -Encoding UTF8 }
$items = @(
  @{ Name = '텔레그램 채널 고르기'; Target = 'tg_pick.bat' }
)
$sh = New-Object -ComObject WScript.Shell
foreach ($it in $items) {
  $lnk = Join-Path $desk ($it.Name + '.lnk')
  $tgt = Join-Path $here $it.Target
  if (Test-Path $lnk) {
    # 이미 바탕화면에 있으면 만든 것으로 기록만 해 둔다(대표가 지우면 다시 만들지 않도록)
    if ($done -notcontains $it.Name) { Add-Content -Path $made -Value $it.Name -Encoding UTF8; $done += $it.Name }
    continue
  }
  if (($done -contains $it.Name) -or -not (Test-Path $tgt)) { continue }
  $s = $sh.CreateShortcut($lnk)
  $s.TargetPath = $tgt
  $s.WorkingDirectory = $here
  $s.Save()
  Add-Content -Path $made -Value $it.Name -Encoding UTF8
  Write-Output ("바탕화면 바로가기 생성(한 번만): " + $it.Name)
}
