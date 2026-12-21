#!/usr/bin/env bash
# Registration is independent of the Josh Room mount and the systemd manager.
set -euo pipefail

case "${1:-}" in
  ''|--rollback) ;;
  *) echo "Usage: $0 [--rollback]" >&2; exit 2 ;;
esac

unit=work-jatt-nrt-tester.service
source_unit="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)/${unit}"
link="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/${unit}"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=${XDG_RUNTIME_DIR}/bus}"

if [[ -e "$link" || -L "$link" ]]; then
  if [[ ! -L "$link" || "$(readlink -- "$link")" != "$source_unit" ]]; then
    echo "Tester service: preserved existing $link" >&2
    exit 0
  fi
elif [[ "${1:-}" == --rollback ]]; then
  exit 0
fi

if ! systemctl --user is-active --quiet default.target 2>/dev/null; then
  echo 'Tester service: user manager unavailable. Container startup will retry.' >&2
  exit 0
fi

if [[ "${1:-}" == --rollback ]]; then
  systemctl --user disable --now "$unit"
else
  # Enabling an absolute path also links the unit into the user search path.
  # Starting an active unit leaves the current MCP session intact.
  systemctl --user enable --now "$source_unit"
  echo "Tester service: enabled. Check journalctl --user -u $unit for readiness."
fi
