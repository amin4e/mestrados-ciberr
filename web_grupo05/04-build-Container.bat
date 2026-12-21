@echo off
echo off

cd /d "%~dp0" || exit /b
call ".\00-environment.bat"

rem Constrói a imagem da aplicação Flask definida no Compose.
"%ContainerBinary%" compose -p "%ProjectName%" -f "%ComposeFile%" build app-leic

pause
