#!/bin/bash
set -e
cd -- "$(dirname -- "${0}")" || exit
source "./00-environment.sh"

echo "Starting the Flask server locally (without a Python application container)..."
echo "Local mode reads the students from the JSON file; no database configuration is needed."

(sleep 3; xdg-open "http://localhost:${Port}/") &
"${Directory_PythonEnv}/bin/flask" --app src.Server:app run --debug --port "${Port}" --host=0.0.0.0
