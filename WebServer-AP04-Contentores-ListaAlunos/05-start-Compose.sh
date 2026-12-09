#!/bin/bash
set -e
cd -- "$(dirname -- "${0}")" || exit
source "./00-environment.sh"

# Inicia a aplicação Flask e as bases de dados em contentores.
"${ContainerBinary}" compose -p "${ProjectName}" -f "${ComposeFile}" up -d

xdg-open "http://localhost:${Port}/"
