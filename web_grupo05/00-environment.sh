#!/bin/bash

Directory_PythonEnv=".venv"
RequirementsFile="requirements.txt"
Port="80"

# Os scripts de contentores executam "<motor> compose".
# ContainerBinary=podman
ContainerBinary="docker"

if [ "${ContainerBinary}" = "podman" ]; then
    export PODMAN_COMPOSE_PROVIDER="podman-compose"
fi

ComposeFile="ComposeListaAlunos.yaml"
ProjectName="lista-alunos-leic-compose"
