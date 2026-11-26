#!/usr/bin/env bash
set -euo pipefail
curl --fail --silent --show-error http://127.0.0.1:8000/health/
curl --fail --silent --show-error http://127.0.0.1:8000/ | python3 -c 'import sys; assert "Seu próximo encontro" in sys.stdin.read()'
curl --fail --silent --show-error http://127.0.0.1:8000/api/v1/atividades/ | python3 -c 'import json,sys; assert isinstance(json.load(sys.stdin)["results"], list)'
