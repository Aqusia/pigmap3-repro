#!/bin/bash
# usage: podrun.sh <cmd...>   — run inside the ORFS image with experiments/ mounted at /work
exec podman run --rm -v "$(cd "$(dirname "$0")/.." && pwd)":/work -w /work docker.io/openroad/orfs:26Q4-615-g8ba54e723 "$@"
