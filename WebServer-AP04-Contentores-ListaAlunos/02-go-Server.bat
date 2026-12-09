@echo off
echo off

cd /d "%~dp0" || exit /b
call ".\00-environment.bat"

echo Starting the Flask server locally (without a Python application container)...
echo Local mode reads the students from the JSON file; no database configuration is needed.

set FLASK_APP=src.Server:app

set FLASK_BIN="%Directory_PythonEnv%\Scripts\flask"

echo FLASK_BIN= %FLASK_BIN%

start "" %FLASK_BIN% --app %FLASK_APP% run --debug --port %Port% --host=0.0.0.0

start "" http://localhost:%Port%/
