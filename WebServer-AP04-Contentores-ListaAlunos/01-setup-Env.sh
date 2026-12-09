#!/bin/bash
set -e
cd -- "$(dirname -- "${0}")" || exit
source "./00-environment.sh"

echo "Creating Python environment..."
python3 -m venv "${Directory_PythonEnv}"

echo "Updating pip..."
"${Directory_PythonEnv}/bin/python" -m pip install --upgrade pip

echo "Installing Flask and database drivers for local and container modes..."
"${Directory_PythonEnv}/bin/python" -m pip install Flask mysql-connector-python 'psycopg[binary]' oracledb
