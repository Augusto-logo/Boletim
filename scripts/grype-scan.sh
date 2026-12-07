#!/usr/bin/env bash
# Scan project dependencies and container images for known vulnerabilities with Grype.
# Usage: scripts/grype-scan.sh <backend|frontend|containers|all>
# Requires grype (https://github.com/anchore/grype); containers also require Docker.
set -euo pipefail

TARGET="${1:-all}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG="$ROOT/.grype.yaml"
FAIL_ON_SEVERITY="${GRYPE_FAIL_ON_SEVERITY:-high}"

if ! command -v grype >/dev/null 2>&1; then
  echo "grype não encontrado no PATH; instale em https://github.com/anchore/grype" >&2
  exit 1
fi

# Dependências são lidas apenas dos manifestos/lockfiles: o diretório local contém
# ambientes virtuais e binários de terceiros que geram achados fora do escopo.
declare -A MANIFESTS=(
  [backend]="backend/uv.lock backend/pyproject.toml"
  [frontend]="frontend/pnpm-lock.yaml frontend/package.json"
)

scan_dependencies() {
  local label="$1"
  shift
  local files=()
  for relative_path in "$@"; do
    files+=("$ROOT/$relative_path")
  done
  echo "Grype: dependências de ${label}"
  grype "file:${files[0]}" \
    --config "$CONFIG" \
    --only-fixed \
    --fail-on "$FAIL_ON_SEVERITY" \
    --output table
}

scan_image() {
  local image="$1"
  if ! docker image inspect "$image" >/dev/null 2>&1; then
    echo "Grype: imagem ${image} não existe localmente; construa-a com docker build antes de escanear."
    return 0
  fi
  echo "Grype: imagem ${image}"
  grype "$image" \
    --config "$CONFIG" \
    --only-fixed \
    --fail-on "$FAIL_ON_SEVERITY" \
    --output table
}

case "$TARGET" in
  backend) scan_dependencies backend ${MANIFESTS[backend]} ;;
  frontend) scan_dependencies frontend ${MANIFESTS[frontend]} ;;
  containers)
    scan_image boletim-backend:local
    scan_image boletim-frontend:local
    ;;
  all)
    scan_dependencies backend ${MANIFESTS[backend]}
    scan_dependencies frontend ${MANIFESTS[frontend]}
    scan_image boletim-backend:local
    scan_image boletim-frontend:local
    ;;
  *)
    echo "Uso: $0 <backend|frontend|containers|all>" >&2
    exit 2
    ;;
esac
