#!/usr/bin/env bash
set -euo pipefail

workspace_root="${1:-/workspaces}"
name=icc-nrt-summaries-tester

is_tester_checkout() {
  local dir="$1" origin
  [[ -d "$dir" && -O "$dir" && ! -L "$dir" && -e "$dir/.git" &&
     -f "$dir/package.yaml" && -f "$dir/icc_actions.py" ]] || return 1
  origin="$(git -C "$dir" config --local --get remote.origin.url 2>/dev/null)" || return 1
  case "${origin%.git}" in
    "https://github.com/mygainwell/$name"|"git@github.com:mygainwell/$name"|"ssh://git@github.com/mygainwell/$name") ;;
    *) return 1 ;;
  esac
}

# Josh Room materializes after container creation. Wait without delaying the
# editor or choosing an arbitrary room when several copies are present.
last_reason=''
while true; do
  if ! command -v action-server >/dev/null; then
    reason='Waiting for action-server from the room Brewfile.'
  else
    if [[ -n "${WORK_JATT_TESTER_DIR:-}" ]]; then
      candidates=("$WORK_JATT_TESTER_DIR")
    else
      candidates=("$workspace_root/$name" "$workspace_root"/*/"$name")
    fi
    matches=()
    for candidate in "${candidates[@]}"; do
      if is_tester_checkout "$candidate"; then
        matches+=("$candidate")
      fi
    done
    case "${#matches[@]}" in
      0) reason='Waiting for the mygainwell/icc-nrt-summaries-tester checkout.' ;;
      1) break ;;
      *) reason='Multiple tester checkouts. Set WORK_JATT_TESTER_DIR in the service override.' ;;
    esac
  fi
  if [[ "$reason" != "$last_reason" ]]; then
    echo "$reason" >&2
    last_reason="$reason"
  fi
  sleep 10
done

cd -- "${matches[0]}"
export ICC_TESTER_ARTIFACTS_DIR="${ICC_TESTER_ARTIFACTS_DIR:-$PWD/artifacts}"
exec action-server start --address 127.0.0.1 --port 8080 --no-input --mcp-catalog-mode full
