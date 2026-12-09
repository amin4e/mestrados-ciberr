@echo off
echo off

set Directory_PythonEnv=.venv

set RequirementsFile=requirements.txt

set Port=80

rem Os scripts de contentores executam "<motor> compose".
rem set ContainerBinary=podman
set ContainerBinary=docker

rem O comando "podman compose" encaminha para o fornecedor Podman.
if /I "%ContainerBinary%"=="podman" set "PODMAN_COMPOSE_PROVIDER=podman-compose"

set ComposeFile=ComposeListaAlunos.yaml
set ProjectName=lista-alunos-leic-compose
