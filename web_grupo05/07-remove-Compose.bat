@echo off
cd /d "%~dp0" || exit /b
call ".\00-environment.bat"
"%ContainerBinary%" compose -p "%ProjectName%" -f "%ComposeFile%" down --volumes
pause
