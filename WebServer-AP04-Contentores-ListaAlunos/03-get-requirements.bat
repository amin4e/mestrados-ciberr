@echo off
echo off

cd /d "%~dp0" || exit /b
call ".\00-environment.bat"

echo Getting current requirements
"%Directory_PythonEnv%\Scripts\python" -m pip freeze > "%RequirementsFile%"

pause