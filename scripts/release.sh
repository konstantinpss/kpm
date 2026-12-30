#!/usr/bin/env bash
# Runs only in the release job, on the checkout used to build the artifact.
set -euo pipefail
version=$(cat VERSION)
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Invalid VERSION"; exit 1; }
tag=v$version
sha=$(git rev-parse HEAD)
[[ "$sha" == "$GITHUB_SHA" ]] || { echo "Unexpected checkout"; exit 1; }
case "$GITHUB_EVENT_NAME:$GITHUB_REF" in
  workflow_dispatch:refs/heads/main) manual=true ;;
  "push:refs/tags/$tag") manual=false ;;
  *) echo "Invalid branch or VERSION mismatch"; exit 1 ;;
esac
zip="KPM-$version.zip"
(cd dist && test -s "$zip" && test -s kpm.html && sha256sum -c "$zip.sha256")
cmp kpm.html dist/kpm.html
# Resolve a pre-existing tag, including annotated tags, before attaching assets.
refs=$(gh api "repos/$GITHUB_REPOSITORY/git/matching-refs/tags/$tag" --jq '.[].ref')
if grep -Fxq "refs/tags/$tag" <<<"$refs"; then
  target=$(gh api "repos/$GITHUB_REPOSITORY/commits/$tag" --jq '.sha')
  [[ $target == "$sha" ]] || { echo "$tag belongs to another commit"; exit 1; }
elif $manual; then
  gh api --method POST "repos/$GITHUB_REPOSITORY/git/refs" -f ref="refs/tags/$tag" -f sha="$sha" >/dev/null
else
  echo "Tag missing"; exit 1
fi
if gh release view "$tag" >/dev/null 2>&1; then
  echo "$tag already released. No changes."
  exit 0
fi
title="KPM $tag"
if [[ $version == 0.12.1 ]]; then title+=" — Lighting, Independent Web UI and Releases"; fi
gh release create "$tag" dist/* --verify-tag --prerelease --title "$title" --generate-notes
