#!/usr/bin/env python3
"""Reserve the bottom tab strip space on the old-android NTP."""

from pathlib import Path
import sys


NEW_TAB_PAGE = Path("chrome/android/java/src/org/chromium/chrome/browser/ntp/NewTabPage.java")
MARKER = "Helium: reserve bottom tab strip space on old-android NTP."
OLD = """        final int bottomMargin =
                mBrowserControlsStateProvider.getBottomControlsHeight()
                        - mBrowserControlsStateProvider.getBottomControlOffset();
"""
NEW = """        int bottomMargin =
                mBrowserControlsStateProvider.getBottomControlsHeight()
                        - mBrowserControlsStateProvider.getBottomControlOffset();
        // Helium: reserve bottom tab strip space on old-android NTP.
        if (mBrowserControlsStateProvider.getControlsPosition()
                == BrowserControlsStateProvider.ControlsPosition.BOTTOM) {
            bottomMargin += mTabStripHeightSupplier.get();
        }
"""


def patch(root: Path) -> bool:
    path = root / NEW_TAB_PAGE
    if not path.is_file():
        raise SystemExit(f"Expected Chromium file not found: {path}")
    text = path.read_text(encoding="utf-8")
    if MARKER in text:
        print(f"NTP_BOTTOM_INSET_ALREADY_PATCHED {path}")
        return False
    if OLD not in text:
        raise SystemExit(f"NTP bottom margin anchor not found in {path}")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print(f"NTP_BOTTOM_INSET_PATCHED {path}")
    return True


if __name__ == "__main__":
    patch(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
