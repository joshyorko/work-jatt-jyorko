# Work-JATT maintenance robot

An RCC robot that keeps Work-JATT's pinned dependencies current and proposes
every change as one reviewed pull request. It replaces the old
`.vscode/update-josh-room.sh` updater.

## What it updates

Each phase is allowlist-driven: a file, action, or package not named under
`allowlists/` is left alone. A phase that fails keeps its files untouched and
the other phases still run.

| Phase | Allowlist | Edits | Verification before the edit |
|---|---|---|---|
| joshyorko/plugins pin | `plugins_pin.json` | `.devcontainer/plugins.lock`, the pin in `README.md` | Fetches the newest `main` commit and runs the setup script's own `ensure_checkout` and Luna Factory V1 staging (`.devcontainer/scripts/ensure-agent-workflows.py`) |
| Josh Room VSIX | `josh_room.json` | `.devcontainer/josh-room.env` | Newest stable `vX.Y.Z-standalone-vsix` release; checksum from its `SHA256SUMS`, cross-checked against GitHub's asset digest; VSIX downloaded and verified by `.devcontainer/scripts/stage-josh-room.sh` |
| RCC release | `rcc.json` | `rcc.env` | Newest stable `joshyorko/rcc` release (`max_major: null` means no cap); checksum is GitHub's SHA-256 asset digest |
| GitHub Actions | `github_actions.json` | `.github/workflows/*.yml`, `.github/actions/*/action.yml` | Newest stable release within `max_major`, pinned as `owner/repo@<commit>  # <tag>` |
| Python packages | `python_packages.json` | this robot's `conda.yaml` pip pins | Newest stable, unyanked PyPI release within `max_major` (`null` means no cap) |
| uv provider tool | `uv_tool.json` | `rcc.uv-version` in this robot's `conda.yaml` | Newest stable `astral-sh/uv` release within `max_major` |

The phases never downgrade, and they ignore drafts and prereleases.

The robot requires RCC v18.20.1 or newer. One exact `rcc.uv-version` pin
selects uv for both `uv-runtime` (Python) and `uv` (PyPI packages). The
`pip:` group lists those packages. The task itself needs no uv package.

We deliberately replaced the Linux-specific `tool-lock` and its committed
archive and binary checksums with RCC-managed release verification. The
updater edits only the version scalar. During provisioning, RCC selects the
platform download, verifies its checksums and caches the verified tool.
CI rebuilds the candidate environment before opening a PR, so a failed
download or verification blocks the PR. The RCC executable itself remains
checksum-pinned in `rcc.env`, and CI still runs on Linux x86_64.

`conda.yaml` is the robot's environment source of truth. `robot.yaml` lists
top-level `environment_*_freeze.yaml` files ahead of it, but they are ignored
by Git and must not be committed: RCC would prefer the freeze and keep its old
transitive pins after the robot bumps `conda.yaml`. RCC writes a fresh freeze
to `output/` on every run for reference.

`rcc.env` at the repository root is the only place the RCC version and
checksum live. `.github/actions/setup-rcc` installs or reuses that exact binary
and checks both its checksum and its reported version. Do not copy RCC
version literals into workflows.

## Logging

`robocorp.tasks` auto-logs project code (calls, arguments, and local variables)
into `output/log.html`. `pyproject.toml` excludes `maintenance_robot.common`,
the GitHub client that holds the API token. The `maintenance` task also marks
`token`, `authorization`, and `secret` as sensitive variable names and hides
the `GITHUB_TOKEN`/`GH_TOKEN` values. By default `robocorp.log` only treats
names containing `password` or `passwd` as sensitive. Phase summaries are
printed to the console with `log.console_message` and added to `log.html` as
`log.info`/`log.warn`/`log.critical` messages and a summary table.

## Certificates

`robocorp-truststore` lets `robocorp.tasks` make Python's `ssl` use the
operating system's certificate store (for example behind a TLS-inspecting
proxy). Without it, every task run warns. The phases' own network calls go
through `curl` and `git`, which already use the system store.

## Local commands

From the repository root:

```bash
rcc run -r automation/maintenance-robot/robot.yaml -t unit-tests --silent
GITHUB_TOKEN="$(gh auth token)" rcc run -r automation/maintenance-robot/robot.yaml -t maintenance --silent
git diff
```

`maintenance` edits the working tree and writes `output/maintenance_report.json`,
`output/maintenance_pr_body.md`, and `output/log.html`; it does not commit or
push. Without a token, GitHub API calls are limited to 60 an hour.

Unit tests use synthetic releases and need no network. The two
`test_tasks.py` checks need `robocorp-log` and skip on host Python.

## CI

`.github/workflows/rcc-maintenance.yml` runs only on manual dispatch (Actions tab
or `gh workflow run rcc-maintenance.yml`):

1. Installs RCC from `rcc.env`, caches `ROBOCORP_HOME`, and runs `unit-tests`.
2. Runs `maintenance`. A failed phase does not stop the run.
3. Installs the candidate RCC from the updated `rcc.env` and runs `unit-tests`
   again, rebuilding the robot from its updated `conda.yaml`. If that fails,
   no PR is opened.
4. Uploads the report and opens or updates one PR on `maintenance/automated`,
   then fails the job if any phase failed.

The PR step needs a token:

- **`MAINTENANCE_TOKEN`** (recommended): a fine-grained token on this
  repository with Contents, Pull requests, and Workflows write access. It is
  required to push GitHub Actions pin updates under `.github/`, and its PRs
  trigger other workflows.
- Without it, the workflow falls back to `GITHUB_TOKEN`. That works only after
  enabling **Settings > Actions > General > Allow GitHub Actions to create and
  approve pull requests**, and `.github/` changes are held back with a note in
  the PR body.
