#!/bin/sh
# Fetch the submodules at the pinned commits and apply our patches (safe to run again).
set -e
cd "$(dirname "$0")/.."
git submodule update --init lib/abc lib/alice lib/mockturtle
apply() { # submodule patch
  if git -C "$1" apply --reverse --check "../../patches/$2" 2>/dev/null; then
    echo "already applied: $2"
  else
    git -C "$1" apply "../../patches/$2" && echo "applied: $2"
  fi
}
apply lib/alice alice-no-pybind11.patch
apply lib/mockturtle mockturtle-choice-view-gcc14.patch
