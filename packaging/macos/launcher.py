"""PyInstaller entry point for the macOS admin-console app bundle.

PyInstaller needs a script path, not a console-script entry point, so this
one-liner just defers to the real GUI ``main`` in
:mod:`picasso_registry.admin.qt` (the same callable as the
``picasso-registry-admin-gui`` console script).
"""

import sys

from picasso_registry.admin.qt import main

if __name__ == "__main__":
    sys.exit(main())
