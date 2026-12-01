#!/usr/bin/env bash
# Usage: permprof.sh <tag> <modules>  -- installs the modules under cProfile in throwaway containers
# and dumps every permission, group, access and external id the install generated.
set -euo pipefail
TAG=$1
MODULES=$2
ROOT=$PWD
OUT=$PWD/.local/permprof-$TAG
mkdir -p "$OUT"
chmod 777 "$OUT"
NET=permprof-$TAG-net
DB=permprof-$TAG-db
cleanup() {
  docker rm -f "$DB" "permprof-$TAG-odoo" >/dev/null 2>&1 || true
  docker network rm "$NET" >/dev/null 2>&1 || true
}
trap cleanup EXIT
cleanup
docker network create "$NET" >/dev/null
docker run -d --name "$DB" --network "$NET" -e POSTGRES_PASSWORD=prof -e POSTGRES_USER=prof -e POSTGRES_DB=prof \
  postgres:18 >/dev/null
for _ in $(seq 60); do
  docker exec "$DB" pg_isready -U prof -d prof >/dev/null 2>&1 && break
  sleep 1
done
odoo() {
  docker run --rm -i --name "permprof-$TAG-odoo" --network "$NET" --user root \
    -v "$ROOT/src/core/modules:/mnt/extra-addons:ro" -v "$OUT:/output" \
    --entrypoint python3 medilab-odoo:ci "$@"
}
OPTS=(--db_host "$DB" --db_user prof --db_password prof --database prof --data-dir /var/lib/odoo/prof
  --stop-after-init --no-http --log-level=warn)
odoo -m odoo "${OPTS[@]}" --init base
odoo -m odoo shell "${OPTS[@]}" < "$ROOT/tools/scripts/demo_bootstrap_set_country.py"
odoo -m odoo "${OPTS[@]}" --init l10n_vn
odoo -m odoo shell "${OPTS[@]}" < "$ROOT/tools/scripts/demo_bootstrap_accounting.py"
start=$(date +%s)
odoo -m cProfile -o /output/install.prof -m odoo "${OPTS[@]}" --init "$MODULES"
echo "INSTALL_SECONDS $(($(date +%s) - start))"
odoo -m odoo shell "${OPTS[@]}" < "$ROOT/tools/scratch/permprof_state.py"
odoo - < "$ROOT/tools/scratch/permprof_stats.py"
