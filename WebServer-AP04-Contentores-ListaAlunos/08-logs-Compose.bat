@echo off
cd /d "%~dp0" || exit /b
call ".\00-environment.bat"
"%ContainerBinary%" compose -p "%ProjectName%" -f "%ComposeFile%" logs -f app-leic mysql-db-leic postgres-db-leic oracle-db-leic
