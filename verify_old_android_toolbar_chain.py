#!/usr/bin/env python3
"""Audit the final old-android toolbar/tab patch state after all scripts run."""
from pathlib import Path
import re
import sys


TOOLBAR_MANAGER = Path("chrome/android/java/src/org/chromium/chrome/browser/toolbar/ToolbarManager.java")
TOOLBAR_CONTAINER = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/top/"
    "ToolbarControlContainer.java"
)
LAYOUT_MANAGER = Path("chrome/android/java/src/org/chromium/chrome/browser/compositor/layouts/LayoutManagerImpl.java")
BOTTOM_SCENE = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/bottom/"
    "ScrollingBottomViewSceneLayer.java"
)
BOTTOM_CONTROLS_BINDER = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/bottom/"
    "BottomControlsViewBinder.java"
)
STRIP_MANAGER = Path(
    "chrome/android/java/src/org/chromium/chrome/browser/compositor/overlays/strip/"
    "StripLayoutHelperManager.java"
)
NATIVE_SCENE = Path("chrome/browser/android/compositor/scene_layer/tab_strip_scene_layer.cc")
BOTTOM_APP_BAR_MARKER = "Helium: old-android bottom app bar is always the one-row address bar."
NTP_BOTTOM_INSET_MARKERS = (
    "Helium: use actual bottom controls additional height on old-android NTP.",
    "Helium: reserve bottom tab strip space on old-android NTP.",
)
CONTROL_CONTAINER_HEIGHT_MARKER = "Helium: old-android control container uses one toolbar row."


def read(root: Path, relative: Path) -> str:
    path = root / relative
    if not path.is_file():
        raise SystemExit(f"FINAL_AUDIT ERROR missing {path}")
    return path.read_text(encoding="utf-8")


def require(text: str, needle: str, path: Path, label: str) -> None:
    if needle not in text:
        raise SystemExit(f"FINAL_AUDIT ERROR {label}: missing {path}: {needle}")
    print(f"FINAL_AUDIT FOUND {label}: {path}")


def audit(root: Path) -> None:
    manager = read(root, TOOLBAR_MANAGER)
    ntp = read(root, Path("chrome/android/java/src/org/chromium/chrome/browser/ntp/NewTabPage.java"))
    responsive_dimens = read(root, Path("chrome/android/java/res/values-sw600dp/dimens.xml"))
    container = read(root, TOOLBAR_CONTAINER)
    binder = read(root, BOTTOM_CONTROLS_BINDER)
    layout = read(root, LAYOUT_MANAGER)
    bottom = read(root, BOTTOM_SCENE)
    strip = read(root, STRIP_MANAGER)
    native = read(root, NATIVE_SCENE)

    require(manager, "private boolean shouldHideDesktopTabStrip()", TOOLBAR_MANAGER, "desktop tab setting")
    require(manager, "syncOldAndroidTabStripState(controlsPosition);", TOOLBAR_MANAGER, "position callback resync")
    require(manager, BOTTOM_APP_BAR_MARKER, TOOLBAR_MANAGER, "bottom app bar initialization height")
    require(
        manager,
        "Helium: reserve bottom toolbar space for web contents.",
        TOOLBAR_MANAGER,
        "web contents bottom inset",
    )
    if not any(
        marker in manager
        for marker in ("getApplicationBottomInsetSupplier()", "getApplicationBottomInsetTracker()")
    ):
        raise SystemExit(
            "FINAL_AUDIT ERROR application viewport inset supplier/tracker: "
            f"missing {TOOLBAR_MANAGER}"
        )
    print(f"FINAL_AUDIT FOUND application viewport inset supplier/tracker: {TOOLBAR_MANAGER}")
    if not any(marker in ntp for marker in NTP_BOTTOM_INSET_MARKERS):
        raise SystemExit(
            "FINAL_AUDIT ERROR NTP bottom tab inset: missing "
            f"{Path('chrome/android/java/src/org/chromium/chrome/browser/ntp/NewTabPage.java')}: "
            f"{NTP_BOTTOM_INSET_MARKERS}"
        )
    print(
        "FINAL_AUDIT FOUND NTP bottom tab inset: "
        f"{Path('chrome/android/java/src/org/chromium/chrome/browser/ntp/NewTabPage.java')}"
    )
    require(
        responsive_dimens,
        CONTROL_CONTAINER_HEIGHT_MARKER,
        Path("chrome/android/java/res/values-sw600dp/dimens.xml"),
        "control container one-row height",
    )
    require(
        responsive_dimens,
        '<dimen name="control_container_height">56dp</dimen>',
        Path("chrome/android/java/res/values-sw600dp/dimens.xml"),
        "control container 56dp height",
    )
    if (
        "BottomBarUtils.getBottomBarHeight(\n                                mActivity,\n                                mToolbarPositionSupplier.get() == ControlsPosition.BOTTOM)" in manager
        or "mToolbarPositionSupplier.get() == ControlsPosition.BOTTOM\n                                ? mControlContainer.getToolbarHeight()" in manager
        or "Helium: old-android bottom app bar uses one-row toolbar height." in manager
    ):
        raise SystemExit("FINAL_AUDIT ERROR bottom app bar initialization still has a conditional legacy height")
    require(
        container,
        "int toolbarAndTabStripHeight = effectiveTabStripHeight + getToolbarHeight();",
        TOOLBAR_CONTAINER,
        "position-aware toolbar row height",
    )
    require(
        container,
        "int effectiveTabStripHeight = tabletToolbar ? 0 : tabStripHeight;",
        TOOLBAR_CONTAINER,
        "top keeps tab-strip height and bottom suppresses it",
    )
    require(
        container,
        "mToolbarLayoutHeight\n                            + (bottomToolbar ? 0 : mTabStripHeight)",
        TOOLBAR_CONTAINER,
        "measurement supports top and bottom toolbar positions",
    )
    require(
        container,
        "mutateToolbarLayoutParams().topMargin = bottomToolbar ? 0 : mTabStripHeight;",
        TOOLBAR_CONTAINER,
        "toolbar child margin follows the active position",
    )
    require(binder, "import org.chromium.base.Log;", BOTTOM_CONTROLS_BINDER, "bottom binder diagnostic import")
    coordinator = read(root, Path(
        "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/bottom/"
        "BottomControlsCoordinator.java"
    ))
    require(
        coordinator,
        "Helium: bottom controls coordinator geometry diagnostic.",
        Path("chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/bottom/BottomControlsCoordinator.java"),
        "bottom coordinator diagnostic",
    )
    require(binder, "Helium: bottom controls binder geometry diagnostic.", BOTTOM_CONTROLS_BINDER, "bottom binder diagnostic")
    if "int toolbarAndTabStripHeight = getToolbarHeight();" in container:
        raise SystemExit("FINAL_AUDIT ERROR toolbar row height drops the top tab-strip space")
    require(layout, "TopToolbarOverlayCoordinator.class", LAYOUT_MANAGER, "toolbar overlay order")
    require(layout, "StripLayoutHelperManager.class", LAYOUT_MANAGER, "tab overlay order")
    require(bottom, "public boolean isSceneOverlayTreeShowing()", BOTTOM_SCENE, "bottom scene visibility")
    if "return false;" in bottom[bottom.index("public boolean isSceneOverlayTreeShowing()"):bottom.index("public boolean isSceneOverlayTreeShowing()") + 220]:
        raise SystemExit(f"FINAL_AUDIT ERROR bottom scene is permanently disabled: {BOTTOM_SCENE}")
    require(strip, "getActiveStripLayoutHelper().getStripLayoutTabsToRender()", STRIP_MANAGER, "tab scene population")
    require(strip, "updateOffsetTag(null)", STRIP_MANAGER, "bottom offset tag clearing")
    if layout.count("Helium: keep the tab strip in front of the toolbar scene on old-android.") != 1:
        raise SystemExit("FINAL_AUDIT ERROR duplicate tab overlay marker in LayoutManagerImpl.java")
    if not (
        layout.index("ScrollingBottomViewSceneLayer.class")
        < layout.index("TopToolbarOverlayCoordinator.class")
        < layout.index("StripLayoutHelperManager.class")
    ):
        raise SystemExit(
            "FINAL_AUDIT ERROR expected overlay order: bottom scene < toolbar scene < tab scene"
        )
    print("FINAL_AUDIT PASS old-android toolbar/tab final state")


if __name__ == "__main__":
    audit(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
