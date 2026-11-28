#!/usr/bin/env bash
# Commit + push de estado/ com retentativas (sem force-push). Uso: fabrica_commit.sh "mensagem"
set -uo pipefail
set +x
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add estado/canal-dia
if git diff --cached --quiet; then echo "estado sem mudanças"; exit 0; fi
git commit -q -m "$1 $(TZ=America/Sao_Paulo date +%Y-%m-%dT%H:%M:%S%z)"
for i in 1 2 3 4 5 6; do
  git pull -q --rebase --autostash origin main || { git rebase --abort 2>/dev/null; sleep $((i * 5)); continue; }
  if git push -q origin HEAD:main; then echo "estado enviado"; exit 0; fi
  sleep $((i * 5))
done
echo "::error::não consegui dar push do estado"; exit 1
