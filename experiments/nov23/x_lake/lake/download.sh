#!/bin/bash
# download.sh <repo> <revision sha> <file>... : fetch files from huggingface.co into ~/cse216_igg/hf/<repo>@<sha>/
# resumable (curl -C -), generic user agent, no token, no personal details.
G=~/cse216_igg; repo=$1; rev=$2; shift 2
d=$G/hf/${repo//\//__}@$rev; mkdir -p $d
for f in "$@"; do
  mkdir -p "$d/$(dirname $f)"
  for try in 1 2 3 4 5; do
    curl -sS -L -f -C - -A "python-requests/2.32" -o "$d/$f" "https://huggingface.co/$repo/resolve/$rev/$f" && break
    echo "$(date) retry $f"; sleep 10
  done
  echo "$(date) $f $(stat -c %s $d/$f)"
done
(cd $d && sha256sum $(ls | grep -v '\.sha256$') > SHA256SUMS)
echo "$(date) $repo done"
