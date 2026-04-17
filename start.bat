@echo off
chcp 65001 >nul

REM 스크립트가 있는 폴더로 이동
cd /d "%~dp0"

echo ╔══════════════════════════════════════════════╗
echo ║      주간 시간표 서비스 시작 스크립트        ║
echo ╚══════════════════════════════════════════════╝
echo.

REM 의존성 설치
echo [1/2] 의존성 설치 중...
pip install -r requirements.txt -q

echo.
echo [2/2] 서버 시작 중...
echo.
echo   브라우저에서 http://localhost:8000 에 접속하세요
echo   종료: Ctrl+C
echo.

python main.py
