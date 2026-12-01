@echo off
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
if not exist data mkdir data
set "LOG=data\daily.log"
echo [%date% %time%] daily_run 시작 >> "%LOG%"
call :find_node

rem 1) 수집: 게시판·텔레그램·방송 자막·방송 타점(직접 기록)
rem 종목 목록(업비트 원화마켓·코스피·코스닥) 갱신 — 신규 상장 코인·종목이 목록에 없어 '종목코드 입력 필요'로 빠지던 문제. 실패하면 기존 목록 유지
rem 멈춘 텔레그램 수집기(3시간 넘게 입력 대기) 정리 — 멈춘 일일 실행이 다음 단계로 넘어가 끝나게 한다
powershell -NoProfile -ExecutionPolicy Bypass -File unstick.ps1 >> "%LOG%" 2>&1
rem 바탕화면 바로가기(텔레그램 채널 고르기 등) — 없을 때만 만든다
powershell -NoProfile -ExecutionPolicy Bypass -File make_shortcuts.ps1 >> "%LOG%" 2>&1
python -u markets.py >> "%LOG%" 2>&1
python -u yt_posts.py >> "%LOG%" 2>&1
python -u tg_collect.py --auto < nul >> "%LOG%" 2>&1
python -u yt_live.py >> "%LOG%" 2>&1
rem 봇에 밀린 메시지(별칭 등록·취소·직접 기록)를 먼저 처리해 그날 자막 추출에 바로 반영
if defined NODE "%NODE%" live.mjs --once >> "%LOG%" 2>&1
rem 김이사 대행 수신함(드라이브 call-verify-inbox) — 받아서 봇 명령과 같은 규칙으로 처리(콜 기록·소급·취소·관심종목·별칭)
python -u drive_inbox.py >> "%LOG%" 2>&1
if defined NODE "%NODE%" inbox.mjs >> "%LOG%" 2>&1
if exist data\anthropic.json (
  python -u extract_calls.py >> "%LOG%" 2>&1
) else (
  if defined NODE "%NODE%" extract_rules.mjs >> "%LOG%" 2>&1
)
rem 관심종목: 방송·게시판에서 강조된 종목을 후보로 올려 텔레그램으로 알림(대표가 "관심 승인 번호"로 확정)
if defined NODE "%NODE%" watch_scan.mjs >> "%LOG%" 2>&1
rem 관심종목 가격 확인 예약작업이 없으면 등록(업데이트로 새로 생긴 작업 — schedule_all 을 다시 돌리지 않아도 되게)
schtasks /query /tn CallVerifyWatch >nul 2>&1 || powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0watch_task.ps1" >> "%LOG%" 2>&1

rem 2) 검증: 원장 갱신 → 시세 → 시뮬레이션 → 성적표(웹·HTML) — 매일 갱신해 웹에서 일간으로 확인
if not defined NODE (
  echo Node.js 가 없어 검증 단계를 건너뜁니다 >> "%LOG%"
  goto :export
)
"%NODE%" run.mjs parse data\yt_result.json >> "%LOG%" 2>&1
"%NODE%" run.mjs merge >> "%LOG%" 2>&1
rem 추가한 텔레그램 채널(tg_pick — 예: 스윙관점방)의 글 콜 → 장부. 사생팬·정보 알림 채널은 제외
if exist data\result.json (
  "%NODE%" run.mjs parse data\result.json --tg >> "%LOG%" 2>&1
  "%NODE%" run.mjs merge >> "%LOG%" 2>&1
)
if exist data\live_calls.json (
  "%NODE%" run.mjs parse data\live_calls.json >> "%LOG%" 2>&1
  "%NODE%" run.mjs merge >> "%LOG%" 2>&1
)
python -u fetch_prices.py >> "%LOG%" 2>&1
"%NODE%" run.mjs sim >> "%LOG%" 2>&1
"%NODE%" report_html.mjs >> "%LOG%" 2>&1
if exist data\site.json python -u publish.py >> "%LOG%" 2>&1
if exist data\tg_bot.json python -u notify.py --daily >> "%LOG%" 2>&1

:export
rem 3) 건강검진: 수집·추출·검증이 조용히 실패하지 않았는지 숫자로 확인 → data\health.txt (드라이브에 함께 올라감)
python -u health.py --notify >> "%LOG%" 2>&1
python -u export_drive.py >> "%LOG%" 2>&1
echo [%date% %time%] daily_run 끝 >> "%LOG%"
exit /b 0

:find_node
set "NODE="
where node >nul 2>&1 && set "NODE=node"
if not defined NODE if exist "%ProgramFiles%\nodejs\node.exe" set "NODE=%ProgramFiles%\nodejs\node.exe"
if not defined NODE if exist "%LocalAppData%\Programs\nodejs\node.exe" set "NODE=%LocalAppData%\Programs\nodejs\node.exe"
exit /b 0
