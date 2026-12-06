#!/usr/bin/env bash
# Deploy de homologação local. O chamador fornece os segredos no ambiente.
set -euo pipefail
cd "$(dirname "$0")/.."
image=${1:?Uso: bash scripts/deploy.sh imagem:versao}
mkdir -p .deploy
previous=''
if [[ -f .deploy/current-image ]]; then previous=$(cat .deploy/current-image); fi
export APP_IMAGE="$image"
docker image inspect "$APP_IMAGE" >/dev/null 2>&1 || docker pull "$APP_IMAGE"
if docker compose up -d --no-build --wait --wait-timeout 120; then
  printf '%s\n' "$image" > .deploy/current-image
  printf 'Deploy saudável: %s\n' "$image"
else
  printf 'Deploy falhou: %s\n' "$image" >&2
  if [[ -n "$previous" && "$previous" != "$image" ]]; then
    export APP_IMAGE="$previous"
    docker compose up -d --no-build --wait --wait-timeout 120
    printf 'Rollback saudável: %s\n' "$previous" >&2
  fi
  exit 1
fi
