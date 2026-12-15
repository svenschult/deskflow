# Den Compose-Namen aus dem geprüften Installationspfad ableiten.
case "$PWD" in
    /opt/deskflow/test/app/deployment)
        export COMPOSE_FILE=compose.yaml:test.yaml COMPOSE_PROJECT_NAME=deskflowtest ;;
    /opt/deskflow/app/deployment)
        export COMPOSE_FILE=compose.yaml COMPOSE_PROJECT_NAME=deskflow ;;
    *) exit 1 ;;
esac
export COMPOSE_PROGRESS=plain
