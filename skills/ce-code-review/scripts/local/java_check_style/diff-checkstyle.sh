#!/bin/bash
set -o pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

unset GIT_DIR
unset HEAD_DEPTH
unset MODIFIED_ONLY

usage() {
  echo "Usage: $0 -d dir [-n head_depth | -m]" 1>&2
  exit 1
}

while getopts 'd:n:m' o; do
  case "${o}" in
  d)
    GIT_DIR=${OPTARG}
    ;;
  n)
    HEAD_DEPTH=${OPTARG}
    ;;
  m)
    MODIFIED_ONLY=true
    ;;
  *)
    usage
    ;;
  esac
done
shift $((OPTIND - 1))

if [ -z "${GIT_DIR}" ]; then
  usage
fi

# Resolve GIT_DIR to an absolute path so we can safely pass absolute file paths
# to checkstyle regardless of the current working directory.
GIT_DIR=$(cd "$GIT_DIR" && pwd) || {
  echo "Failed to access directory ${GIT_DIR}" 1>&2
  exit 1
}

if [ -n "${MODIFIED_ONLY}" ] && [ -n "${HEAD_DEPTH}" ]; then
  usage
fi

JAR="${SCRIPT_DIR}/diff-checkstyle-v0.0.3.jar"
CONFIG="${SCRIPT_DIR}/megaos-java-checks.xml"

if [ -n "${MODIFIED_ONLY}" ]; then
  echo "directory ${GIT_DIR}"
  # Collect both staged and unstaged Java files against HEAD.
  # Do not use mapfile/readarray here: macOS ships Bash 3.2, which does not
  # provide either builtin. Process substitution keeps the array in this shell
  # while preserving spaces in file names.
  modified_files=()
  modified_files_file=$(mktemp "${TMPDIR:-/tmp}/ce-code-review-java.XXXXXX") || {
    echo "Failed to create a temporary file for modified Java files" 1>&2
    exit 1
  }
  trap 'rm -f "$modified_files_file"' EXIT
  if ! git -C "$GIT_DIR" diff HEAD --name-only --diff-filter=ACMR -- '*.java' > "$modified_files_file"; then
    echo "Failed to list modified Java files in ${GIT_DIR}" 1>&2
    exit 1
  fi
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    modified_files[${#modified_files[@]}]="$f"
  done < "$modified_files_file"
  if [ ${#modified_files[@]} -eq 0 ]; then
    echo "No modified Java files found."
    exit 0
  fi
  printf '%s\n' "${modified_files[@]}"

  # diff-checkstyle's --base-rev/--include-staged-codes options only understand
  # committed revisions; they cannot see unstaged working-tree changes. Pass the
  # modified files directly so the violations in the current working tree are
  # actually reported.
  abs_files=()
  for f in "${modified_files[@]}"; do
    abs_files+=("${GIT_DIR}/${f}")
  done
  result=$(cd "$SCRIPT_DIR" && java -jar "$JAR" -c "$CONFIG" "${abs_files[@]}" 2>&1)
  status=$?
elif [ -n "${HEAD_DEPTH}" ]; then
  echo "directory ${GIT_DIR}"
  echo "head depth ${HEAD_DEPTH}"
  result=$(cd "$SCRIPT_DIR" && java -jar "$JAR" -c "$CONFIG" \
    --git-dir "$GIT_DIR" --base-rev HEAD~"$HEAD_DEPTH" 2>&1)
  status=$?
else
  usage
fi

if [ $status -ne 0 ] || [[ ${result} == *"[ERROR]"* ]]; then
  echo "${result}" 1>&2
  exit 1
fi

echo "${result}"
