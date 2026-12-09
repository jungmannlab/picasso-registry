# Changelog

All notable changes to **picasso-registry** are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this
project adheres to [Semantic Versioning](https://semver.org/). The version is derived from
git tags via setuptools-scm, so cutting a release means: move the `[Unreleased]` notes into a
new `[x.y.z]` section dated today, then `git tag vx.y.z`.

## [Unreleased]

### Changed

- **CI: bump `docker/*` actions off Node 20** (`build-push-action` v6→v7,
  `setup-buildx-action` v3→v4, `login-action` v3→v4, `metadata-action` v5→v6)
  in `docker-image.yml`, clearing the remaining "Node.js 20 is deprecated"
  runner warning (the `actions/*` half was bumped in 0.9.2). Standard
  build/push/login/metadata inputs are unchanged across these majors.

## [0.9.2] - 2026-12-09

### Fixed

- **Token live-reload (SIGHUP) now actually applies on the console-script /
  Docker deployment.** `cli.main` loads the `.env` (including the token map)
  into `os.environ` before handing off to `app.main`, so `app.main`'s own
  "did the process env supply the tokens?" snapshot saw the *file*-sourced map
  and pinned `prefer_env=True` — SIGHUP then re-read the stale process env
  instead of the rotated file. Net effect on every normal deployment (mibweather
  included): **`picasso-registry token add/rotate/revoke` were silently not
  applied live** — a rotated token was rejected and the old one kept working
  until a full container restart. `cli.main` now snapshots the *true* pre-`.env`
  state and passes it to `app.main` (new keyword-only `tokens_from_process_env`
  arg), so the reload reads the file. Regression test exercises the real
  `cli.main` → SIGHUP path. (A genuine process-env token map — e.g. a systemd
  `Environment=` — still wins, unchanged.)

### Changed

- **CI: bump Node-based `actions/*` to v7** (`checkout` v4→v7,
  `setup-python` v5→v7, `upload-artifact` v4→v7) across all workflows, clearing
  the "Node.js 20 is deprecated … forced to run on Node.js 24" runner warning.
  Our usage (`fetch-depth`, `python-version`/`cache`, `name`/`path`/
  `if-no-files-found`) is unchanged across these majors. The `docker/*` actions
  were not affected (not Node-20) and are left as-is.

## [0.9.1] - 2026-12-08

### Added

- **macOS installer for the admin console (CI-built, Apple Silicon).** A new
  `macOS Admin Installer` workflow bundles the PyQt6 admin GUI
  (`picasso_registry.admin.qt`) into a self-contained `.app` via PyInstaller and
  wraps it in a `.dmg`, so the console can live in `/Applications` instead of
  `picasso-registry-admin-gui` from a shell. Runs on demand
  (`workflow_dispatch`) and on `vX.Y.Z` tags (attaches the `.dmg` to the
  Release). The build is **unsigned** — first launch needs a one-time Gatekeeper
  right-click-Open / quarantine strip; notarization is a documented follow-up.
  Packaging lives in `packaging/macos/` (PyInstaller spec + launcher + README).
  Client-only; does not touch the registry service or its unit-test gate.

## [0.9.0] - 2026-11-05

### Changed
- **CI now tests Python 3.11–3.14** (was 3.11/3.12), mirroring the monet /
  PycroFlow matrices; `fail-fast: false` so an exploratory 3.13/3.14 leg can't
  cancel the supported 3.11/3.12 legs.

### Added

- **`setup_config` record type (content-addressed rig configs) + `acquisition_run.setup_config_id`.**
  A new `setup_config` table (`id`, `name`, `content_hash`, `config_yaml`,
  `label`, `created_at`, `extra`) stores a versioned microscope-setup config.
  `POST /setup_config` **dedups by `content_hash`** (idempotent get-or-create —
  re-posting the same hash returns the existing row's id with HTTP 200, not a
  409), via `crud.persist_setup_config` + a UNIQUE constraint. A new nullable
  `acquisition_run.setup_config_id` references it, so a dataset points at the
  exact, content-addressed rig config that produced it (PycroFlow's setups are
  user-local / uncommitted). Client: `register_setup_config(**fields)`. Migration
  `0006_setup_config`; OpenAPI regenerated; round-trip + dedup + FK tests added.
- **SSH admin console (`[admin]` extra) — CLI + PyQt6 GUI.** An SSH-driven admin
  tool (`picasso-registry-admin-cli` / `picasso-registry-admin-gui`) to manage a
  deployed registry — tokens (list/add/rotate/revoke with live SIGHUP reload),
  status/health, logs, restart, and upgrade — **without adding any network admin
  surface**: it drives a new server-side `picasso-registry-admin` wrapper over
  SSH, so the authority stays "shell access to the box" (ADR 001). Layered like
  monet's setup wizard — a Qt-free `picasso_registry.admin.core` (paramiko,
  lazy) with thin CLI + GUI front-ends; `PyQt6` + `paramiko` live in the
  `[admin]` extra so the base package stays dependency-free. The wrapper is
  installed by `install-docker.sh`. Parser/command-building unit tests added
  (no SSH/Qt needed).

## [0.8.0] - 2026-10-30

### Added
- **Containerized deploy — `deploy/install-docker.sh`.** A Docker counterpart to
  `deploy/setup-server.sh` with the same data/token layout (DB bind-mounted at
  `/var/lib/picasso-registry`, token file at `/etc/picasso-registry/registry.env`)
  but no host-Python requirement — the interpreter lives in the image, so this is
  the path for hosts without Python ≥3.11 (e.g. Ubuntu 20.04). Installs Docker if
  missing, builds+tags the image, mints a write+read token on first run, and
  (re)starts the container (`--restart unless-stopped`); re-running is the
  upgrade. Tokens are mounted (not injected as `-e`) so `docker kill
  --signal=HUP` live-reloads them. Documented in `deploy/README.md` (now covers
  both deploy paths) and the README Container section.
- **CI Docker workflow — `.github/workflows/docker-image.yml`.** A `smoke` job
  on every PR/push builds the image and actually runs it (migrate on start,
  bind `0.0.0.0` with a minted token, poll `/health`, assert the version is
  tag-derived) — the safety net that would have caught the stale-Python-floor
  Dockerfile bug before release. A `publish` job (gated on `smoke`) pushes to
  `ghcr.io/<owner>/picasso-registry` on `v*` release tags, so labs can
  `docker pull` a versioned image.
- **`install-docker.sh` can pull a prebuilt image** via `PULL_IMAGE=…` instead
  of cloning + building — the fast path for a new lab box (pairs with the GHCR
  publish above).

### Changed
- **Deploy review hardening (code-review follow-ups).** The Python floor is now
  derived from `pyproject.toml`'s `requires-python` in both deploy scripts (and
  fed to the image via a `PYVER` build-arg) instead of being hardcoded in three
  places, so a future floor bump can't silently drift. The CI image build now
  asserts the reported version isn't the `0.0.1.dev0` fallback (the version
  "safety net" previously only printed it). Branch-ref updates fast-forward to
  the fetched remote tip and abort loudly on divergence instead of swallowing a
  failed `git pull` (no more stale rebuilds). The container health poll waits
  ~30s (matching CI) so a slow first-migration start doesn't emit a spurious
  warning. Token labels sanitize `hostname -s` (fallback `registry-host`) so an
  odd hostname can't abort the install. CI jobs share a Buildx/GHA layer cache
  (no more double full build on release tags) and the image build uses a pip
  cache mount so source edits don't re-fetch the dependency closure.

### Fixed
- **Python floor bumped to 3.11 in the deploy paths.** `deploy/setup-server.sh`
  and the `Dockerfile` still required/based-on Python 3.10 after the repo floor
  moved to `>=3.11`, so a fresh install or image build failed with
  `requires a different Python`. The setup script now gates on ≥3.11 (and
  rebuilds a too-old existing venv instead of reusing it); the image is now
  `python:3.11-slim`.
- **Container image now reports its real version.** The `Dockerfile` is now a
  multi-stage build: a builder stage with `git` lets setuptools-scm stamp the
  tag-derived version into a wheel, which the git-less slim runtime installs
  offline — so an image built from a tagged checkout reports e.g. `0.7.0`
  instead of the `0.0.1.dev0` fallback a git-less build produced.

## [0.7.0] - 2026-10-28

### Added
- **`handoff` table + dataset hand-off state machine (WP-9 Phase A).** The
  **one mutable table** in this otherwise append-only store: operational
  cluster-submit queue state, so a QC-passed dataset is handed to the SLURM
  cluster **exactly once**. One row per dataset (`acquisition_run_id` UNIQUE),
  carried through `ready → claimed → running → done/failed`. Dedicated routes
  (NOT generic CRUD, so arbitrary state writes can't bypass the guards):
  `POST /handoff/ready` (QC gate marks ready — unknown `acquisition_run_id` →
  400, duplicate → 409), `POST /handoff/claim` (**atomic compare-and-set**: a
  single guarded `UPDATE … WHERE state='ready'`; `rowcount 1` → won, `0` → 409
  lost — two concurrent claimers, only one wins; supports "claim next ready"
  when no id is given), `POST /handoff/transition` (guarded `expected → to`;
  illegal/racey edge → 409), and `GET /handoff?state=…` to find work. Legal
  edges only: `ready→claimed`, `claimed→running`, `running→done`,
  `claimed/running→failed`; a `failed` dataset may be re-readied under a bumped
  `attempt`. Client helpers `mark_ready` / `claim_handoff` / `transition_handoff`
  / `list_handoffs` (claim/transition return `None` on a 409 so the caller sees
  win/lose). Migration `0005b_handoff` (down_revision `0005_cohort_metric_range`).
  The run's provenance stays append-only in `analysis_run` / `qc`.
- **`cohort_metric_range` table (WP-7 range write-back, append-only).** The
  WP-7 backfill's learned per-(taxon, metric) expected ranges (`p05`/`p50`/`p95`
  + `n` + `source`) can now be persisted queryably in the registry instead of
  only in a JSON sidecar. One row per (taxon_id, metric) learned-range snapshot;
  append-only like everything else, so a re-derivation inserts a NEW row and
  consumers read the LATEST per (taxon_id, metric) by `created_at` / insertion
  order (the ULID id is time-sortable). Exposed through the generic
  `create`/`get`/`list` + `/bulk` wiring plus a `log_cohort_range(**fields)`
  client shortcut. Migration `0005_cohort_metric_range`. Deliberately does NOT
  touch `sample_taxonomy.expected_metrics` — the recommender-read join is
  WP-10's concern.

### Changed
- Python baseline raised 3.10 → 3.11 (`requires-python`, black `target-version`, CI matrix).

## [0.6.1] - 2026-09-30

### Fixed
- **deploy/setup-server.sh: upgrades now actually restart the service.** The
  stop step was gated on a `list-unit-files | grep -q` pipeline that can fail
  spuriously under `pipefail` (grep -q SIGPIPEs systemctl), and the final
  `systemctl enable --now` is a no-op `start` on an already-running unit — a
  re-run could leave the OLD process serving the new unit file (observed in
  the field: v0.4.0 kept serving after a v0.6.0 install). The stop is now
  unconditional, the start is `systemctl restart`, and the script verifies
  the serving PID's executable lives in the freshly installed venv.

## [0.6.0] - 2026-09-30

### Changed
- **Dashboard compare tab: all column combinations.** X, Y and color-by each
  offer every column (tags, name, started_at, numerics). Categorical values
  on X/Y render as category axes; a numeric color-by renders as a continuous
  Viridis colorscale with a colorbar (rows without a color value plot grey),
  while categorical color-by keeps the grouped legend.

### Added
- **Scripted monet-parity deployment** (`deploy/setup-server.sh` +
  `deploy/picasso-registry.service`): dedicated `registry` system user, venv
  under `/opt/picasso-registry`, source checkout owned by the service user
  (no git dubious-ownership, setuptools-scm versions correctly), hardened
  unit (`ProtectSystem=strict`, `ProtectHome=true` — no `/root` paths), DB
  under `/var/lib/picasso-registry`, tokens via `--env-file` so
  `systemctl reload` live-applies token changes, `alembic upgrade head` as
  `ExecStartPre`. Re-running the script IS the upgrade path (`GIT_REF=vX.Y.Z`);
  it preserves an existing DB + token file and chowns them off root,
  migrating a run-as-root deployment in place. README deploy section
  rewritten around it.

## [0.5.1] - 2026-09-30

### Changed
- **Dashboard: inactive filters stay visible.** Filter controls whose column
  is uniform (or absent) in the loaded data are no longer hidden — they are
  greyed out/disabled with the constant value shown inline (`all (Cy3B)`,
  `power_mw (= 35)`), so what *could* be filtered stays discoverable.

## [0.5.0] - 2026-09-30

### Added
- **Dashboard sidebar filters + service version.** The left bar now offers,
  besides the auto-built categorical selects, **numeric min/max range
  filters** for every numeric column that varies in the loaded data (the
  sweep axes conc/power/exposure and the quality metrics), a **date range**
  on `started_at`, and a **reset-filters** button. The header shows the
  running registry version (fetched from the public `/health`). No contract
  change.

## [0.4.0] - 2026-09-30

### Added
- **WP-DASH: browse / compare / rank dashboard** (`picasso_registry.dashboard`,
  served at `GET /dashboard`). monet's tokenized-web-dashboard topology
  (public HTML shell, localStorage read token, 401 → login overlay) over the
  `Databank_Dashboard` template's views: filterable/sortable measurements
  table + CSV export, the composite quality ranking (FRC↓ NeNA↓ specificity↑
  SBR↑ min-max-normalized, direction-aware, slopes excluded — unit-tested
  against the template's ordering), and a Plotly compare scatter (X/Y/color
  from any columns). Data comes from the new read-scoped
  `GET /dashboard/api/measurements` — a derived flat read model (one row per
  acquisition run joining experiment/channel/analysis/metrics incl.
  `data_source` and `quality_score`), a query cache, not a second source of
  truth. `/dashboard` joins `/health` as the only deliberately public routes
  (asserted by the route-coverage test); `openapi.json` regenerated.

## [0.3.0] - 2026-09-30

### Added
- **`picasso-registry-backfill-liveloc`** (`picasso_registry.backfill_liveloc`,
  `[client]` extra): backfill LiveLocalization V0.7/V0.8 `*_qc.json` files
  into the registry via `/bulk`. Deterministic ULIDs from
  `created`+name+position (mount-independent, so re-runs and copies dedupe),
  metric keys renamed onto the typed columns with everything unmapped
  preserved in `extra`, rows marked `analysis_run.kind="liveloc-qc"` +
  `software_version` so tool-computed metrics stay distinguishable from
  pipeline-recomputed (WP-7) ones, the source qc.json linked as an `artifact`
  (sha256), and **no taxonomy guessing** — the raw `sample` block is kept
  verbatim in `experiment.extra` for a later curated descriptor mapping.
  Idempotent file-level sweep: `--dry-run`, per-file failure isolation, and
  `--data-source acquired|simulated` to stamp A15 provenance at ingest.
- **WP-REG-SIM (A15 / C24): `acquisition_run.data_source` + `sim_params`.**
  Closed-vocabulary acquired-vs-simulated provenance (`"acquired" |
  "simulated"`, validated at the schema layer; NULL on legacy rows =
  unknown) plus the generator's ground-truth/settings JSON. Sims share the
  real run_id (ULID) namespace and are distinguished only by this flag, so
  it must be set at ingest (append-only — no retrofitting); learned
  cohort-range consumers exclude `simulated` by default. Additive Alembic
  migration `0004`; `openapi.json` regenerated.
- **README: systemd deployment guide** (production bare-metal via conda/venv):
  pinned tag install, unit file with `WorkingDirectory` = checkout (alembic) +
  `Environment=PAINT_REGISTRY_URL` (absolute DB path, shared by migration and
  service) + tokens via `--env-file` (keeps `systemctl reload` live token
  reload working — an `EnvironmentFile=` would disable it by precedence),
  upgrade procedure, and the field-seen pitfalls (CHDIR, alembic path, env
  file location, relative SQLite URLs, DB backup).

## [0.2.0] - 2026-09-28

### Added
- **`picasso-registry token` admin CLI** (`picasso_registry.tokens`, ported
  from monet's `monet token` and homed here next to the shared auth helper):
  `add`/`list`/`revoke`/`rotate` generate high-entropy bearer tokens and
  maintain the `PAINT_REGISTRY_TOKENS` map in a `0600` `.env` file — no more
  hand-invented token strings. Labels are validated against the map's
  separator characters (a `,;:#`/whitespace label would corrupt the store),
  and the store is file-only (a shell-exported map never leaks into a fresh
  `.env`). Parametrized (`env_var`/`prog`/hints) so monet can bind to it
  instead of keeping a drifting copy (follow-up monet PR).
- **`--env-file` / `PAINT_REGISTRY_ENV_FILE`** on the service: load
  `PAINT_REGISTRY_*` settings (including the token map and the DB URL, which
  rebinds the import-time engine) from a `.env` (defaults to `./.env` if
  present; process env wins). The console entry point is a new thin
  `picasso_registry.cli` that dispatches `token` and loads the `.env` *before*
  importing the service stack, so the repair tool survives a malformed live
  map and token commands skip the FastAPI/SQLAlchemy import; a malformed map
  on the serve path is a clean usage error, not a traceback. The default-env
  token map is honored on the direct-module path
  (`gunicorn picasso_registry.app:app`) too.
- **SIGHUP auth live-reload** (`app.reload_auth` / `app.install_auth_reload`,
  Unix; in Docker the CMD `exec`s the service so `docker kill --signal=HUP`
  reaches it): re-reads *only* the token key, keeps the documented
  process-env-wins precedence across reloads, treats a deleted `.env` as
  revoke-all, and refuses fail-closed to leave a networked bind with an empty
  map (ADR 001). Installed only when auth is armed, so a token-free dev run
  keeps default SIGHUP semantics. `.env`/`*.env` added to `.dockerignore` so
  a local token store is never baked into an image layer.
- `python-dotenv` added to the `[server]` extra (lazy-imported; the base
  package and `[auth]` stay dependency-free).

## [0.1.0] - 2026-09-28

### Changed
- **Dependency-free base package; runtime deps moved into extras.** The base
  package now declares no runtime dependencies — importing `picasso_registry`
  (and the shared `picasso_registry.auth` helper) no longer drags the DB/service
  stack. Install what you use: `[auth]` (FastAPI only — the shared helper monet
  imports), `[contracts]` (pydantic), `[client]` (requests + python-ulid),
  `[server]` (the full FastAPI service: uvicorn/SQLAlchemy/pydantic/Alembic/
  python-ulid). `[test]`/`[dev]` compose over `[server]`.
  - **Why:** `pip install picasso-registry[auth]` used to pull sqlalchemy,
    alembic and python-ulid (unused by the auth module) into consumers like
    monet's server. It is now FastAPI-only, so a lab using monet's serve API no
    longer installs the registry's migration/DB stack. Preserves the ADR-001
    "one audited auth implementation" (no vendoring/fork).
  - **Action for deployers:** install/run the service with `[server]` (or
    `[server,client]`); the Dockerfile now does this. Contributors keep using
    `[dev]`. A new `tests/test_packaging.py` locks the invariant (auth import
    pulls no DB stack; bare import pulls nothing).

### Added
- **WP-3b — service authentication (shared helper for registry + monet).**
  Implements the ratified auth model (ADR
  `docs/adr/001-service-authentication.md`; Open-Decisions **C18**, "was A9").
  - **Shared auth helper** — new `picasso_registry.auth` module (the `[auth]`
    extra) that monet reuses (WP-12a): a `require_scope('read'|'write')` FastAPI
    dependency, a config/env-driven token→`(scope, label)` map (`AuthConfig` /
    `parse_tokens`, from `PAINT_REGISTRY_TOKENS`, format
    `token:scope:label,…`), and a fail-closed host guard (`is_loopback_host`).
    Static bearer tokens, two capability scopes, `write` a superset of `read`.
  - **Scoped enforcement on every route** — `require_scope('read')` on every
    `GET`, `require_scope('write')` on every `POST`/`bulk`. A missing/unknown
    token is **401**, an insufficient scope (read token → POST) is **403**. The
    scheme is table-driven (`create_app` wires it from the same route factory),
    so no route is silently unprotected.
  - **Fail-closed guard, two layers** — `app.main()` refuses to start bound to a
    non-loopback host unless tokens are configured (fast-fail on the
    console-script/Docker path), and a **request-time net** refuses any
    non-loopback request against a disabled-auth service, so the invariant holds
    even when the module app is served directly (gunicorn/uvicorn, bypassing the
    startup guard). The loopback dev path and the in-memory test mock stay
    zero-config (no tokens ⇒ no auth ⇒ unchanged).
  - **`/health` is public** — the liveness/readiness probe is the one
    intentional carve-out from "read on every GET" (probes/monitors carry no
    bearer token; it exposes only `{status, version}`); the route-coverage test
    asserts it is the *only* unguarded route.
  - **`MockRegistryClient(token=…)`** — the in-memory mock can now authenticate
    against an auth-enabled `make_memory_app(auth=…)`, mirroring
    `RegistryClient`, so dependent repos can test their token handling.
  - **Client bearer support** — `RegistryClient(token=…)` (and
    `BufferedRegistryClient(token=…)`) send `Authorization: Bearer …`; absent ⇒
    no header, so loopback dev and the in-memory mock still work.
  - **Contract + docs** — `openapi.json` regenerated with the `HTTPBearer`
    security scheme on every operation (export-sync test enforces it); README
    "Authentication" section (token config, TLS via reverse proxy or uvicorn
    `--ssl-*`, dashboards behind the proxy, per-machine token storage).
- **WP-3 — MVP hardening (deployable + resilient).**
  - **Resilient, non-blocking client** — new
    `picasso_registry.buffered_client.BufferedRegistryClient`, a best-effort
    wrapper over `RegistryClient`. Writes (`log_*` / `create` / `bulk_ingest`,
    every POST) are appended to a durable on-disk **SQLite outbox** and return
    immediately (`{"buffered": True}`); a background daemon thread replays them
    with exponential backoff until the server is reachable. Reads stay
    synchronous. A registry outage never blocks or raises to the caller (the
    acquisition/analysis hot path keeps running); the buffer survives a process
    crash and is replayed by the next client on the same file. `flush(timeout)`
    drains on demand; `close()`/context-manager stops the flusher.
  - **Idempotent analysis-run writes keyed by `(run_id, module, attempt)`** —
    `analysis_run` gains a nullable `attempt` column and a composite UNIQUE
    `(acquisition_run_id, kind, attempt)` (`kind` == module). A replayed/
    duplicated POST of the same triple returns **409** (reusing the existing
    `Conflict` → 409 mapping), so replay can't create a duplicate row; the
    buffered client treats 409 as already-applied and drops it. SQL NULL-is-
    distinct keeps un-keyed rows append-only and backward compatible. Alembic
    migration `0003`; `openapi.json` regenerated for the new field.
  - **Runnable/configurable service** — `app.main()` now takes
    `--host/--port/--db-url/--reload` (env `PAINT_REGISTRY_HOST` /
    `PAINT_REGISTRY_PORT` / `PAINT_REGISTRY_URL`); added a
    `python -m picasso_registry` entry point (`__main__.py`) equivalent to the
    `picasso-registry` console script.
  - **Container/deploy docs** — a `Dockerfile` (+ `.dockerignore`) and a README
    "Deploy / run" section (bare-metal, container, migrations, pointing a
    client at it, resilient-client guarantees). SQLite default, Postgres-ready.
    `.gitignore` now ignores `*.sqlite` (the client buffer file).
- **S0B-2 — published the shared data contracts.** New `CONTRACTS.md` freeze
  doc (repo root) + importable `picasso_registry.contracts` module freezing the
  four cross-repo shapes: `MetricVector` (a verbatim reuse of `schemas.Metrics`
  — typed groups A–D + `extra` passthrough), `Workflow`/`WorkflowStep` (the
  ordered `[{module, parameters}]` workflow-YAML shape; semantic validation
  stays owned by picasso-workflow's `validate_workflow` + `MODULE_REGISTRY`),
  the `LocalizeFrames` Protocol (freezes the GUI-free
  `picasso.localize.localize_frames(frames, info, params) -> locs` signature —
  the picasso function itself is built later in WP-2), and a pointer to
  picasso-workflow's already-implemented `ModuleSpec` (linked, not rebuilt).
  Not wired into the FastAPI app, so `openapi.json` is unchanged.
- **S0B-1b — A2 multi-axis cohort matching (register C12).** Extends the
  sample-taxon-only `/cohort` to the ratified descriptor axes (append-only,
  backward compatible — add, don't repurpose):
  - `models.py`/`schemas.py`: new nullable columns — `experiment.
    acquisition_modality` (axis 3, closed enum TIRF/HILO/spinning_disk/
    light_sheet; single-valued per experiment), and on `target_channel`
    (axis 2) `target_class` (intracellular_protein/membrane_protein/glycan)
    plus the per-target illumination bundle `exposure_ms` / `laser_power_mW`.
    dimensionality + buffer already lived on `experiment`. Leaf vocabularies
    (cell lines, target *names*) stay open strings. Alembic migration `0002`.
  - `GET /cohort`: independent optional filters — axis-2 (`target`/
    `target_set` name overlap, or the closed `target_class`) and axis-3
    (`modality`/`dimensionality`/`buffer`). The caller passes whichever axes a
    comparison needs; *how much* must match is comparison-dependent and left to
    the caller, so the registry does not hard-code a per-metric required-axes
    policy. Tree-distance ranking and root restriction are preserved within the
    constrained set; a bare `taxon_id` call is byte-for-byte the S0B-1
    behaviour. The closed A2 axes (modality, dimensionality, target_class) are
    validated on write, so a stored value can't diverge from the filter enum.
  - `client.cohort(...)` gains keyword-only params for the new axes (explicit
    allow-list, no `**kwargs`, so a typo'd filter raises; an explicit empty
    `target_set` short-circuits to `[]`). `openapi.json` regenerated.
- **S0B-1 — completed the registry contract.** Full append-only schema
  (`models.py`): the design-doc Part VI table set (experiment, sample_taxonomy,
  sample_tag, target_channel, reagent_provenance, acquisition_run, fov,
  illumination, environment, fluidics_round, sample_morphology, analysis_run,
  metrics with the full A–D typed columns, resource_usage, qc, feedback,
  artifact) plus the Part VII `interpretation` table — everything joins on
  `run_id`.
- `sample_taxonomy` as an adjacency list + materialized path, with pure
  tree-distance / cascade helpers (`taxonomy.py`).
- pydantic schemas mirroring every table (`schemas.py`); `metrics` uses
  `extra="allow"` so novel metrics ride into the JSON `extra` column.
- Full REST surface (`app.py`, `create_app()`): per-table create/read, plus
  `GET /cohort` (taxon tree-distance fallback, ranked, scoped to the same
  taxonomy root with an optional `max_distance` cap), `GET /node_defaults`
  (inherited cascade), and `POST /bulk` (backfill ingest, depth-sorting
  taxonomy so parents precede children). Persistence via `SessionLocal` /
  `get_session`; all tables wired from one `REGISTRY` source of truth.
- Contract invariants enforced: `metrics.analysis_run_id` and
  `acquisition_run.id` (PycroFlow's run_id) are required; creating a taxonomy
  node under a non-existent parent is rejected (400) rather than silently
  rooted; list endpoints return a stable `ORDER BY id`.
- `openapi.json` exported as the committed contract artifact
  (`export_openapi.py`; a test enforces sync).
- `RegistryClient` fleshed out to mirror the endpoints, and an importable
  in-memory mock (`picasso_registry.testing.mock_registry`) for dependent repos.
- Alembic migrations (`alembic/`, initial revision) — SQLite default, Postgres
  via `PAINT_REGISTRY_URL`.
- Test suite: round-trips every table, cohort tree-distance fallback,
  node_defaults cascade, metrics `extra` keys, bulk ingest, append-only (no
  PUT/DELETE), OpenAPI-in-sync, and migration-matches-models.
- Initial repository scaffold: `pyproject.toml` (setuptools-scm, black @79, flake8),
  pre-commit config, CI workflow, `CLAUDE.md`, and a `src/picasso_registry` package
  (db, models, schemas, app, client) with a passing smoke test.

### Changed
- Aligned CI with the hosted-runner merge-gate strategy (S0A-3): split the
  single `ci.yml` into two GitHub-hosted (`ubuntu-latest`) workflows — `Lint`
  (`black --check` + `flake8`) and `Unit Tests (hosted)` (`pytest`, Python
  3.10 + 3.12) — matching picasso-workflow's names so branch-protection required
  checks are consistent across the stack. This repo has no GUI/lab-hardware
  dependency, so there is no self-hosted tier to demote; the unit tier is already
  hermetic (in-memory SQLite via FastAPI `TestClient`, no display/network/config).
- Aligned style & repo management with the DNA-PAINT stack conventions (S0A-2):
  flake8 now ignores `E501` (Black owns line wrapping @79), matching
  picasso-workflow's rule; tagged an initial `v0.0.1` so setuptools-scm resolves
  a version from the tag; confirmed `pip install -e .` resolves from wheels on
  the 3.10 container with no source builds. No behaviour change.
- Aligned `CLAUDE.md` with the DNA-PAINT stack standing-context template (S0A-1):
  current branch, build/test/lint commands, versioning + changelog-on-release
  rule, a repo-specific architecture summary, standing pointers into the shared
  `planning/` docs, and the contract locations. `.gitignore` now keeps `.claude/`
  and `CLAUDE.local.md` ignored while `CLAUDE.md` stays tracked.
- `persist`/`_row` now fold unknown top-level keys into the JSON `extra` column
  for every table that has one (not just `metrics`), so novel provenance fields
  are preserved rather than silently dropped; an explicit `extra` dict wins over
  a loose top-level key of the same name. `persist_metrics` folded into
  `persist` (one code path).

### Fixed
- **Post-merge code-review findings (S0B-1).**
- `GET /cohort` root filter escapes SQL `LIKE` metacharacters, so a taxon id
  containing `_`/`%` (e.g. `a_b`) can no longer match sibling roots (`axb`).
- Unknown provenance fields posted to any table with an `extra` column are
  preserved in `extra` instead of being silently discarded.
- A caller-supplied `sample_taxonomy.path` is now ignored; the materialized
  path is always derived from `parent_id`, so it can't contradict the tree and
  corrupt cohort distance / node-defaults inheritance.
- Re-posting an already-stored `acquisition_run` id returns **409 Conflict**
  (idempotent-retry safe) instead of a 500 with a SQL stack trace.
- An empty-string `acquisition_run.id` is rejected (422) instead of being
  replaced by a server-minted ULID, upholding the run_id invariant.
- `GET /cohort` selects only the columns it ranks on (not whole ORM rows) and
  falls back to exact-node matches for a path-less taxon rather than scanning
  every root.
- The migration-vs-models test now checks per-table columns and nullability,
  not just the set of table names, catching column drift in CI.
