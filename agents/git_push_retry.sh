#!/usr/bin/env bash
# Push HEAD to main, rebasing on concurrent commits (the collector also pushes data). Retries 5 times.
for i in 1 2 3 4 5; do
  git pull --rebase origin main && git push origin HEAD:main && exit 0
  sleep $((i * 3))
done
echo "::error::could not push after 5 attempts"; exit 1
