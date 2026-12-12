#!/usr/bin/env bash
# One-time setup: Wonda (git submodule), ESBMC 8.6, UAutomizer (SV-COMP 2025) and the Python env.
#
# usage: scripts/setup.sh          tools + .venv (enough to grade invariants and rebuild the tables)
#        scripts/setup.sh --gen    also .venv-gen with vLLM, for sampling new invariants on a GPU
#
# Safe to re-run: every step skips what is already in place. Linux x86_64 only (both verifiers
# ship x86_64 Linux binaries). Needs git, curl, unzip, Python >= 3.10 and Java 21.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
GEN=0
for a in "$@"; do
  case $a in
    --gen) GEN=1 ;;
    -h|--help) sed -n 2,9p "$0"; exit 0 ;;
    *) echo "unknown option: $a" >&2; exit 2 ;;
  esac
done

say()  { printf '\033[1m==> %s\033[0m\n' "$*"; }
die()  { printf '\033[31merror:\033[0m %s\n' "$*" >&2; exit 1; }
warn() { printf '\033[33mwarning:\033[0m %s\n' "$*" >&2; }

# ---------------------------------------------------------------- prerequisites
say "Checking prerequisites"
[ "$(uname -s)" = Linux ] && [ "$(uname -m)" = x86_64 ] \
  || die "ESBMC and UAutomizer are shipped as Linux x86_64 binaries; this is $(uname -s) $(uname -m)."
for c in git curl unzip python3 sha256sum; do
  command -v $c >/dev/null || die "'$c' not found. On Ubuntu: sudo apt install git curl unzip python3 python3-venv coreutils"
done
python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' \
  || die "Python >= 3.10 needed, found $(python3 --version)"
if ! command -v java >/dev/null; then
  warn "java not found. UAutomizer needs Java 21: sudo apt install openjdk-21-jre-headless"
else
  JV=$(java -version 2>&1 | sed -nE '1s/.*version "([0-9]+).*/\1/p')
  [ "${JV:-0}" -ge 21 ] 2>/dev/null || warn "UAutomizer needs Java 21 or newer, found Java ${JV:-unknown}: sudo apt install openjdk-21-jre-headless"
fi

# ---------------------------------------------------------------- Wonda (submodule)
say "Wonda (git submodule third_party/wonda)"
if [ -e .git ]; then
  git submodule update --init third_party/wonda
elif [ ! -f third_party/wonda/wonda/core/ast_program.py ]; then
  # not a git checkout (e.g. a GitHub zip download): clone the pinned commit instead
  WONDA_COMMIT=678ab76b3db3ffb5cd21a726b9036cf4d8d5329b
  rm -rf third_party/wonda
  git clone -q https://github.com/idopinto/wonda.git third_party/wonda
  git -C third_party/wonda checkout -q $WONDA_COMMIT
fi
[ -f third_party/wonda/wonda/core/ast_program.py ] || die "third_party/wonda is empty"

# ---------------------------------------------------------------- verifiers
# fetch <url> <sha256> <dest>: download once into third_party/downloads and check the hash
fetch() {
  mkdir -p third_party/downloads
  local f=third_party/downloads/$3
  if [ ! -f "$f" ] || ! echo "$2  $f" | sha256sum -c --status; then
    curl -fL --progress-bar --retry 3 -o "$f.part" "$1"
    mv "$f.part" "$f"
  fi
  echo "$2  $f" | sha256sum -c --status || die "checksum mismatch for $f (delete it and retry)"
}

say "ESBMC 8.6 (bounded check)"
if [ ! -x third_party/esbmc/release/bin/esbmc ]; then
  fetch https://github.com/esbmc/esbmc/releases/download/v8.6/esbmc-linux.zip \
        07b00b4a2590fe285edb5ce063ca2e5fbb368bbe556cfe139014c173717637f6 esbmc-linux.zip
  rm -rf third_party/esbmc && unzip -q third_party/downloads/esbmc-linux.zip -d third_party/esbmc
  chmod +x third_party/esbmc/release/bin/esbmc
fi
third_party/esbmc/release/bin/esbmc --version

say "UAutomizer, SV-COMP 2025 release 0.3.0-dev-d790fec (full verifier)"
if [ ! -f third_party/uautomizer/UAutomizer-linux/Ultimate.py ]; then
  fetch https://zenodo.org/api/records/14209043/files/uautomizer.zip/content \
        2f374c35d92ab5304fa5e682a53976aa0c9029ef68f1949394b6a8e8d0c41985 uautomizer.zip
  rm -rf third_party/uautomizer && unzip -q third_party/downloads/uautomizer.zip -d third_party/uautomizer
fi
echo "third_party/uautomizer/UAutomizer-linux/Ultimate.py"
rm -rf third_party/downloads   # the zips are only needed once

# ---------------------------------------------------------------- Python
# A symlink left over from an old checkout layout would point outside the repo; replace it.
[ -L .venv ] && { warn "replacing the .venv symlink ($(readlink .venv)) with a real environment"; rm .venv; }
say "Python environment .venv (grading, tables, figures, model download)"
if command -v uv >/dev/null; then
  [ -x .venv/bin/python ] || uv venv -q .venv
  uv pip install -q --python .venv/bin/python -r requirements.txt
else
  [ -x .venv/bin/python ] || python3 -m venv .venv
  .venv/bin/pip install -q --upgrade pip
  .venv/bin/pip install -q -r requirements.txt
fi

if [ $GEN = 1 ]; then
  say "Generation environment .venv-gen (vLLM; needs an NVIDIA GPU to run)"
  if command -v uv >/dev/null; then
    [ -x .venv-gen/bin/python ] || uv venv -q --python 3.12 .venv-gen
    uv pip install -q --python .venv-gen/bin/python -r requirements-gen.txt
  else
    [ -x .venv-gen/bin/python ] || python3 -m venv .venv-gen
    .venv-gen/bin/pip install -q --upgrade pip
    .venv-gen/bin/pip install -q -r requirements-gen.txt
  fi
fi

say "Done. Next: 'make check' grades three invariants with both tools (under a minute)."
