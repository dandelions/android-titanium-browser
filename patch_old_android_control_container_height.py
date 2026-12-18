#!/usr/bin/env python3
"""Use one toolbar row for the old-android control container."""

from pathlib import Path
import sys


DIMENS = Path("chrome/android/java/res/values-sw600dp/dimens.xml")
MARKER = "Helium: old-android control container uses one toolbar row."
OLD = "    <dimen name=\"control_container_height\">96dp</dimen>"
NEW = "    <!-- Helium: old-android control container uses one toolbar row. -->\n    <dimen name=\"control_container_height\">56dp</dimen>"


def patch(root: Path) -> bool:
    path = root / DIMENS
    if not path.is_file():
        raise SystemExit(f"Expected Chromium file not found: {path}")
    text = path.read_text(encoding="utf-8")
    if MARKER in text:
        print(f"CONTROL_CONTAINER_HEIGHT_ALREADY_PATCHED {path}")
        return False
    if OLD not in text:
        raise SystemExit(f"Control container height anchor not found in {path}")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print(f"CONTROL_CONTAINER_HEIGHT_PATCHED {path}")
    return True


if __name__ == "__main__":
    patch(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
