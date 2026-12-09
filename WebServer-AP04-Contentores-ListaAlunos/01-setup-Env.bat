::@echo off
::echo off

::cd /d "%~dp0" || exit /b
::call ".\00-environment.bat"

::echo Creating Python environment...
::python -m venv %Directory_PythonEnv%

::echo Updating pip...
::%Directory_PythonEnv%\bin\python.exe -m pip install --upgrade pip

::echo Installing Flask and database drivers for local and container modes...
::"%Directory_PythonEnv%\bin\python.exe" -m pip install Flask mysql-connector-python psycopg[binary] oracledb

::pause

@echo off
echo off

cd /d "%~dp0" || exit /b
call ".\00-environment.bat"

echo Creating Python environment...
python -m venv %Directory_PythonEnv%

echo Updating pip...
"%Directory_PythonEnv%\Scripts\python.exe" -m pip install --upgrade pip

echo Installing Flask and database drivers for local and container modes...
"%Directory_PythonEnv%\Scripts\python.exe" -m pip install Flask mysql-connector-python psycopg[binary] oracledb

pause