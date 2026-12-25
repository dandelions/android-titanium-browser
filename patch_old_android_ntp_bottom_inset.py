#!/usr/bin/env python3
"""Reserve the actual bottom controls inset on the old-android NTP."""

from pathlib import Path
import sys


NEW_TAB_PAGE = Path("chrome/android/java/src/org/chromium/chrome/browser/ntp/NewTabPage.java")
STATE_PROVIDER = Path(
    "chrome/browser/browser_controls/android/java/src/org/chromium/chrome/browser/browser_controls/"
    "BrowserControlsStateProvider.java"
)
BROWSER_CONTROLS_MANAGER = Path(
    "chrome/android/java/src/org/chromium/chrome/browser/fullscreen/BrowserControlsManager.java"
)
MARKER = "Helium: use actual bottom controls additional height on old-android NTP."


def patch_state_provider(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if "getBottomControlsAdditionalHeight()" in text:
        return False
    anchor = "    int getBottomControlsHeight();\n"
    if anchor not in text:
        raise RuntimeError(f"Bottom controls height anchor not found in {path}")
    addition = """    int getBottomControlsHeight();

    /** @return Additional height occupied below the bottom controls. */
    int getBottomControlsAdditionalHeight();
"""
    path.write_text(text.replace(anchor, addition, 1), encoding="utf-8")
    return True


def patch_manager(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if "public int getBottomControlsAdditionalHeight()" in text:
        return False
    anchor = "    @Override\n    public int getBottomControlsMinHeight() {\n"
    if anchor not in text:
        raise RuntimeError(f"Bottom controls min-height anchor not found in {path}")
    addition = """    @Override
    public int getBottomControlsAdditionalHeight() {
        return mBottomControlsAdditionalHeight;
    }

    @Override
    public int getBottomControlsMinHeight() {
"""
    path.write_text(text.replace(anchor, addition, 1), encoding="utf-8")
    return True


def patch_ntp(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if MARKER in text:
        return False
    old = """        int bottomMargin =
                mBrowserControlsStateProvider.getBottomControlsHeight()
                        - mBrowserControlsStateProvider.getBottomControlOffset();
        // Helium: reserve bottom tab strip space on old-android NTP.
        if (mBrowserControlsStateProvider.getControlsPosition()
                == BrowserControlsStateProvider.ControlsPosition.BOTTOM) {
            bottomMargin += mTabStripHeightSupplier.get();
        }
"""
    new = """        int bottomMargin =
                mBrowserControlsStateProvider.getBottomControlsHeight()
                        - mBrowserControlsStateProvider.getBottomControlOffset();
        // Helium: use actual bottom controls additional height on old-android NTP.
        if (mBrowserControlsStateProvider.getControlsPosition()
                == BrowserControlsStateProvider.ControlsPosition.BOTTOM) {
            int additionalHeight =
                    mBrowserControlsStateProvider.getBottomControlsAdditionalHeight();
            bottomMargin += additionalHeight > 0 ? additionalHeight : mTabStripHeightSupplier.get();
        }
"""
    if old in text:
        path.write_text(text.replace(old, new, 1), encoding="utf-8")
        return True
    current = """        final int bottomMargin =
                mBrowserControlsStateProvider.getBottomControlsHeight()
                        - mBrowserControlsStateProvider.getBottomControlOffset();
"""
    if current not in text:
        raise RuntimeError(f"Existing NTP bottom inset anchor not found in {path}")
    current_replacement = """        int bottomMargin =
                mBrowserControlsStateProvider.getBottomControlsHeight()
                        - mBrowserControlsStateProvider.getBottomControlOffset();
        // Helium: use actual bottom controls additional height on old-android NTP.
        if (mBrowserControlsStateProvider.getControlsPosition()
                == BrowserControlsStateProvider.ControlsPosition.BOTTOM) {
            int additionalHeight =
                    mBrowserControlsStateProvider.getBottomControlsAdditionalHeight();
            bottomMargin += additionalHeight > 0 ? additionalHeight : mTabStripHeightSupplier.get();
        }
"""
    path.write_text(text.replace(current, current_replacement, 1), encoding="utf-8")
    return True
    return True


def patch(root: Path) -> bool:
    paths = [root / relative for relative in (NEW_TAB_PAGE, STATE_PROVIDER, BROWSER_CONTROLS_MANAGER)]
    missing = [path for path in paths if not path.is_file()]
    if missing:
        raise FileNotFoundError(", ".join(str(path) for path in missing))
    changed = (
        patch_state_provider(root / STATE_PROVIDER)
        | patch_manager(root / BROWSER_CONTROLS_MANAGER)
        | patch_ntp(root / NEW_TAB_PAGE)
    )
    headless_path = root / Path(
        "chrome/android/java/src/org/chromium/chrome/browser/app/tabmodel/HeadlessBrowserControlsStateProvider.java"
    )
    headless_text = headless_path.read_text(encoding="utf-8")
    if "getBottomControlsAdditionalHeight()" not in headless_text:
        anchor = """    public int getBottomControlsHeight() {
        return 0;
    }
"""
        if anchor not in headless_text:
            raise RuntimeError(f"Headless bottom controls height anchor not found in {headless_path}")
        headless_text = headless_text.replace(
            anchor,
            anchor + """
    @Override
    public int getBottomControlsAdditionalHeight() {
        return 0;
    }
""",
            1,
        )
        headless_path.write_text(headless_text, encoding="utf-8")
        changed = True
    print(f"{MARKER} {'patched' if changed else 'already active'}")
    return changed


if __name__ == "__main__":
    try:
        patch(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
    except (FileNotFoundError, RuntimeError, OSError) as error:
        print(f"[patch_old_android_ntp_bottom_inset] {error}", file=sys.stderr)
        raise SystemExit(1)
