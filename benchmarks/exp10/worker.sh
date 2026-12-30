#!/usr/bin/env bash
# On the isolated CPU worker only. Build has network; execution never does.
set -euo pipefail
set -C
umask 077
[[ $(uname -s) == Linux ]] || { echo 'Disposable Linux CPU worker required' >&2; exit 1; }
cd "$(dirname "$0")/../.."
limits=(--network none --read-only --user 10001 --cap-drop ALL --security-opt no-new-privileges
        --cpus 2 --memory 6g --memory-swap 6g --pids-limit 128 --tmpfs /tmp:rw,nosuid,nodev,size=3g)
# /tmp must hold EvalPlus's ground-truth cache pickle for all 40 MBPP+ tasks; 512m hit ENOSPC.
id=
cleanup() {
  if [[ -n $id ]]; then
    timeout -k 5s 30s docker rm -f "$id" >/dev/null || { echo "Check worker cleanup: $id" >&2; exit 1; }
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP
create_job() {
  local image
  image=$(<"$1/image-id.txt")
  shift
  [[ $image =~ ^sha256:[a-f0-9]{64}$ ]] || exit 2
  [[ $(docker image inspect --format '{{.Id}}' "$image") == "$image" ]] || exit 2
  id=$(docker create "${limits[@]}" -e "VAJRA_IMAGE_ID=$image" --entrypoint /bin/sh "$@" "$image" \
    -c "python -u dev.py $action --out /tmp/result.json >&2 && cat /tmp/result.json")
}
run_job() {
  timeout -k 10s "$1" docker start --attach "$id" > "$2"
  [[ $(docker inspect --format '{{.State.ExitCode}}' "$id") == 0 ]] || exit 1
  python3 -m json.tool "$2" >/dev/null
}
case ${1:-} in
  smoke)
    [[ $# == 2 ]] || exit 2
    mkdir -- "$2"
    docker build -f benchmarks/exp10/Dockerfile.cpu --iidfile "$2/image-id.txt" .
    action=smoke
    create_job "$2"
    for file in dev40.json packages.txt release.sha256; do
      docker cp "$id:/home/worker/$file" "$2/"
    done
    run_job 30m "$2/smoke.json"
    ;;
  score)
    [[ $# == 4 && $3 == /* && $3 != *,* && -d $3 && ! -L $3 ]] || exit 2
    [[ $(find "$3" -mindepth 1 -maxdepth 1 -printf '%f\n' | sort) == $'complete.json\npairs.jsonl\nrun.json' ]] || exit 2
    for file in complete.json pairs.jsonl run.json; do
      [[ -f "$3/$file" && ! -L "$3/$file" ]] || exit 2
    done
    action='score --run /input'
    create_job "$2" --mount "type=bind,src=$3,dst=/input,readonly"
    run_job 45m "$4"
    ;;
  *) echo 'worker.sh smoke NEW_CHECK_DIR | score CHECK_DIR ABSOLUTE_INPUT_DIR NEW_RESULT' >&2; exit 2 ;;
esac
