#!/bin/bash
set -e
cd -- "$(dirname -- "${0}")" || exit
source "./00-environment.sh"

echo "Getting current requirements"
"${Directory_PythonEnv}/bin/python" -m pip freeze > "${RequirementsFile}"
