#!/bin/bash
set -e
cd -- "$(dirname -- "${0}")" || exit
source "./00-environment.sh"

"${ContainerBinary}" compose -p "${ProjectName}" -f "${ComposeFile}" logs -f app-leic mysql-db-leic postgres-db-leic oracle-db-leic
