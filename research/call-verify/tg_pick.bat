@echo off
if "%~1"=="" ( cmd /k ""%~f0" run" & exit /b )
chcp 65001 >nul
cd /d "%~dp0"
echo === 텔레그램 수집 채널 다시 고르기 ===
echo  * 먼저 멈춰 있던 검은 창(일일 실행)이 끝났거나 닫혔는지 확인하세요.
echo    그 창이 남아 있으면 "database is locked" 오류가 납니다.
echo  * 목록에서 ★ 표시가 지금 수집 중인 채널입니다. 계속 받을 채널 번호까지 함께 적으세요.
echo  * 새로 넣는 채널은 지금부터 올라오는 글만 받습니다.
echo.
python -u tg_collect.py --pick
echo.
echo ---------------------------------------------
echo 끝났습니다. 이 창은 닫아도 됩니다. (기록: data\tg_run.log)
