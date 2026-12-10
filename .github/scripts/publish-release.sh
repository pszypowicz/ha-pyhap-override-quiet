#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
Build the HACS zip for an annotated release tag and publish the GitHub release.

Usage: publish-release.sh --tag <vX.Y.Z> [--output <file>] [--dry-run]

Flags:
  --tag <vX.Y.Z>   Annotated tag to release. Its manifest.json version must
                   match. Required.
  --output <file>  Path of the zip to build. Default: pyhap_override_quiet.zip
  --dry-run        Build the zip and print the release title and notes
                   without publishing.
  -h, --help       Show this help.

The zip holds the files of custom_components/pyhap_override_quiet at the tag,
at the root of the archive, which is the layout HACS expects for zip_release.
The tag subject becomes the release title after the tag name, and the tag body
becomes the release notes. Create the tag with --cleanup=verbatim if the notes
contain Markdown headings, because git strips lines that start with '#'.

Example:
  git tag -a v2.0.0 --cleanup=verbatim -F notes.md
  publish-release.sh --tag v2.0.0 --dry-run
USAGE
}

tag=""
output="pyhap_override_quiet.zip"
dry_run=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --tag) tag="${2:?--tag needs a value}"; shift 2 ;;
    --output) output="${2:?--output needs a value}"; shift 2 ;;
    --dry-run) dry_run=true; shift ;;
    -h | --help) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [[ -z "$tag" ]]; then
  echo "Missing required --tag" >&2
  usage >&2
  exit 2
fi
if [[ ! "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "Tag $tag does not match vX.Y.Z" >&2
  exit 1
fi
if [[ "$(git cat-file -t "refs/tags/$tag" 2>/dev/null)" != "tag" ]]; then
  echo "Tag $tag is missing or is not an annotated tag" >&2
  exit 1
fi

component="custom_components/pyhap_override_quiet"
manifest_version="$(git show "$tag:$component/manifest.json" \
  | python3 -c 'import json, sys; print(json.load(sys.stdin)["version"])')"
if [[ "v$manifest_version" != "$tag" ]]; then
  echo "manifest.json version $manifest_version at $tag does not match the tag" >&2
  exit 1
fi

git archive --format=zip --output="$output" "$tag:$component"

subject="$(git for-each-ref "refs/tags/$tag" --format='%(contents:subject)')"
notes="$(git for-each-ref "refs/tags/$tag" --format='%(contents:body)')"
title="$tag"
if [[ -n "$subject" ]]; then
  title="$tag - $subject"
fi

if $dry_run; then
  echo "Built $output:"
  python3 -m zipfile -l "$output"
  echo
  echo "Title: $title"
  echo "Notes:"
  echo "$notes"
  exit 0
fi

gh release create "$tag" "$output" --verify-tag --title "$title" --notes "$notes"
