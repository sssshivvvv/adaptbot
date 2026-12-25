#!/usr/bin/env bash
# Fetch the folder code/ of one commit of the AdaptBot repository: fetch_records.sh <commit> <target folder>
set -euo pipefail
commit=$1
target=$2
mkdir -p "$target"
cd "$target"
git init -q .
git config gc.auto 0
git remote add origin https://github.com/sssshivvvv/adaptbot.git
git sparse-checkout set --no-cone /code/
for try in 1 2 3 4 5; do
  git fetch -q --depth 1 --filter=blob:none origin "$commit" && break
  echo "fetch: attempt $try failed"
  sleep 5
done
for try in 1 2 3 4 5; do
  git checkout -q "$commit" && break
  echo "checkout: attempt $try failed"
  sleep 5
done
rm -rf .git
find code -name '__pycache__' -prune -exec rm -rf {} +
count=$(find code -path '*experiment_results*' -name results.json | wc -l)
echo "recorded results: $count"
test "$count" -eq 192
