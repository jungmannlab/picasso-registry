# PyInstaller spec — macOS .app bundle for the picasso-registry admin console.
#
# Bundles the PyQt6 GUI (picasso_registry.admin.qt:main) plus its lazy SSH
# transport (paramiko / cryptography) into a self-contained, windowed .app. The
# app is a laptop-side client only — it SSHes into a deployed registry and adds
# no network admin surface (ADR 001).
#
# Build (from the repo root, on macOS):
#     pyinstaller packaging/macos/picasso-registry-admin.spec
# CI drives this and wraps the resulting .app in a .dmg; see
# .github/workflows/macos-admin-installer.yml.
#
# The version is injected via the PR_ADMIN_VERSION env var (setuptools-scm
# derives it in CI); outside CI it falls back to a dev placeholder so a local
# build still works.

import os

from PyInstaller.utils.hooks import collect_submodules

_version = os.environ.get("PR_ADMIN_VERSION", "0.0.0+local")

# paramiko defers most imports; pull its tree in explicitly so SSH works in the
# frozen app. PyQt6 is handled by PyInstaller's bundled hook.
hiddenimports = collect_submodules("paramiko")

block_cipher = None

a = Analysis(
    [os.path.join(SPECPATH, "launcher.py")],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # Trim heavy, unused GUI/science stacks that otherwise bloat the bundle.
    excludes=["tkinter", "matplotlib", "numpy", "PIL", "PySide6", "PyQt5"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="picasso-registry-admin",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,  # windowed GUI app, no terminal
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,  # native arch of the runner (arm64 on macos-latest)
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="picasso-registry-admin",
)

app = BUNDLE(
    coll,
    name="Picasso Registry Admin.app",
    icon=None,
    bundle_identifier="org.jungmannlab.picasso-registry-admin",
    version=_version,
    info_plist={
        "CFBundleName": "Picasso Registry Admin",
        "CFBundleDisplayName": "Picasso Registry Admin",
        "CFBundleShortVersionString": _version,
        "NSHighResolutionCapable": True,
        # Admin console is a utility, not a document-based app.
        "LSApplicationCategoryType": "public.app-category.developer-tools",
    },
)
