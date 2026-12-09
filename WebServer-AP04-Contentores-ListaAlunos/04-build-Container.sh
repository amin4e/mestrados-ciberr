#!/bin/bash
set -e
cd -- "$(dirname -- "${0}")" || exit
source "./00-environment.sh"

# Constrói a imagem da aplicação Flask definida no Compose.
"${ContainerBinary}" compose -p "${ProjectName}" -f "${ComposeFile}" build app-leic
