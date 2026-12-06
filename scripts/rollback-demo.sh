#!/usr/bin/env bash
# Usa duas imagens locais/publicadas fornecidas pelo chamador; preserva o banco.
set -euo pipefail
cd "$(dirname "$0")/.."
baseline=${1:?Informe imagem baseline}
candidate=${2:?Informe imagem candidata}
bash scripts/deploy.sh "$baseline"
export APP_IMAGE="$baseline"
marker=$(docker compose exec -T web python manage.py shell -c "from agenda.models import Activity; from django.utils import timezone; a=Activity.objects.create(title='Evidência rollback', city='Brasília', place='Parque', starts_at=timezone.now(), capacity=10, published=True); print(a.pk)" | tail -n 1)
bash scripts/deploy.sh "$candidate"
bash scripts/smoke.sh
# Simula uma imagem defeituosa: mesmo contrato de build, processo não inicia.
docker build --build-arg APP_VERSION=0.0.0-failure -t agenda-rollback-failure:local -f - . <<'DOCKERFILE'
FROM python:3.12-slim
CMD ["python", "-c", "raise SystemExit('falha intencional de inicializacao')"]
DOCKERFILE
if bash scripts/deploy.sh agenda-rollback-failure:local; then
  echo 'ERRO: a imagem defeituosa foi aceita' >&2
  exit 1
fi
# O deploy anterior deve ter sido restaurado automaticamente.
[[ $(cat .deploy/current-image) == "$candidate" ]]
export APP_IMAGE="$candidate"
expected=$(docker image inspect "$candidate" --format '{{.Id}}')
actual=$(docker inspect "$(docker compose ps -q web)" --format '{{.Image}}')
[[ "$actual" == "$expected" ]]
docker compose exec -T web python manage.py shell -c "from agenda.models import Activity; assert Activity.objects.filter(pk=int('$marker'), title='Evidência rollback').exists()"
bash scripts/smoke.sh
# Também demonstra a seleção explícita de uma versão anterior.
bash scripts/deploy.sh "$baseline"
export APP_IMAGE="$baseline"
docker compose exec -T web python manage.py shell -c "from agenda.models import Activity; assert Activity.objects.filter(pk=int('$marker')).exists()"
bash scripts/smoke.sh
bash scripts/deploy.sh "$candidate"
printf 'Rollback automático e manual verificados; registro %s preservado.\n' "$marker"
