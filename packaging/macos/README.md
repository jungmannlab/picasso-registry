# macOS admin-console installer

Packaging for the laptop-side **admin console** (`picasso_registry.admin.qt`)
as a native macOS app — so you can keep it in `/Applications` instead of running
`picasso-registry-admin-gui` from a shell. The app is a client only: it SSHes
into a deployed registry and drives the server-side `picasso-registry-admin`
wrapper (no network admin surface — ADR 001).

## Getting a build

CI builds it on an Apple Silicon runner. The workflow
(`.github/workflows/macos-admin-installer.yml`) runs:

- **on demand** — Actions tab → *macOS Admin Installer* → *Run workflow*; grab
  the `.dmg` from the run's **Artifacts**.
- **on release** — pushing a `vX.Y.Z` tag attaches the `.dmg` to the GitHub
  Release.

## Installing (unsigned build → one-time Gatekeeper step)

The `.dmg` is **unsigned**, so macOS quarantines it on first launch. Install
once with either:

- Open the `.dmg`, drag the app to **Applications**, then **right-click the app
  → Open** and confirm (only needed the first time); or
- Strip the quarantine flag from a shell:

  ```bash
  xattr -dr com.apple.quarantine "/Applications/Picasso Registry Admin.app"
  ```

## Building locally

```bash
python -m pip install -e ".[admin]" pyinstaller
pyinstaller --clean --noconfirm packaging/macos/picasso-registry-admin.spec
# → "dist/Picasso Registry Admin.app"
```

## Making it double-click-clean (future)

A signed + **notarized** build installs with no Gatekeeper prompt. That needs an
Apple Developer ID ($99/yr): add the signing cert + notary credentials as repo
secrets, set `codesign_identity` in the `.spec`, and add `codesign` +
`xcrun notarytool submit`/`stapler` steps to the workflow. Deferred until there's
a developer account — unsigned is sufficient for internal lab use.
