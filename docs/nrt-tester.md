# NRT tester in Work-JATT

The container registers `nrt-tester` in the Codex, Claude Code and GitHub
Copilot CLI user profiles before the editor attaches. A systemd user
service then runs the tester on `http://127.0.0.1:8080/mcp`. It uses the room's Action Server installation
and the tester package's own RCC environment. The first start can take a few
minutes while RCC downloads dependencies.

## Check readiness

```bash
systemctl --user status work-jatt-nrt-tester.service --no-pager
journalctl --user -u work-jatt-nrt-tester.service -n 15 --no-pager
codex mcp get nrt-tester
claude mcp get nrt-tester
copilot mcp get nrt-tester
```

An active service can still be waiting for a checkout or building the
environment. Look for the local MCP endpoint in the journal and a connected
status in Claude. A new Codex session should list `check_verint_lab_readiness`
among the tester tools. Listing tools requires no live evaluation or AWS call.

## How a room is selected

The launcher waits for `action-server` from the room Brewfile and one
user-owned `icc-nrt-summaries-tester` checkout directly under `/workspaces`
or one room below it. It checks the Git origin for the expected
`mygainwell/icc-nrt-summaries-tester` repository and requires both
`package.yaml` and `icc_actions.py`. Only use trusted checkouts. Action Server
runs code from the selected working tree, including local edits.

With multiple checkouts, select the intended directory in a user override.
Run `systemctl --user edit work-jatt-nrt-tester.service` and supply the
absolute path in place of the example.

```ini
[Service]
Environment=WORK_JATT_TESTER_DIR=/workspaces/example-room/icc-nrt-summaries-tester
```

After changing rooms or editing the override, run
`systemctl --user restart work-jatt-nrt-tester.service` when no calls are
active. Repeated provider setup leaves a running tester alone.

## Access and data

Keep port 8080 on loopback. Other processes on the same host can reach it.
Do not expose it through a public tunnel or forward it to another machine.
The tester includes actions that can change live systems. Client registration
does not run those actions or refresh credentials. Use the tester's existing
sign-in flow and its private user configuration in
`~/.config/icc-nrt-summaries-tester/.env`. Keep credentials out of the unit
and client configuration. Artifacts default to the selected checkout's
`artifacts/` directory.

To stop just the service, run
`systemctl --user stop work-jatt-nrt-tester.service`. The next container
startup enables it again. To remove the Work-JATT service link and stop
the process, run `bash .devcontainer/scripts/setup-nrt-tester.sh --rollback`.
The [provider rollback](../README.md#codex-claude-code-and-github-copilot-cli-setup) also removes
unchanged client entries that Work-JATT installed.
