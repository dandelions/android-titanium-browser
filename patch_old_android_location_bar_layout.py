#!/usr/bin/env python3
"""Avoid an Android 9 desktop-mode layout-parameter cast during toolbar startup."""

from pathlib import Path
import sys


LOCATION_BAR_TABLET = Path(
    "chrome/browser/ui/android/omnibox/java/src/org/chromium/chrome/browser/omnibox/LocationBarTablet.java"
)
TOOLBAR_MANAGER = Path(
    "chrome/android/java/src/org/chromium/chrome/browser/toolbar/ToolbarManager.java"
)
TOOLBAR_PHONE = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/top/"
    "ToolbarPhone.java"
)
TOOLBAR_CONTROL_CONTAINER = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/top/"
    "ToolbarControlContainer.java"
)
TOP_TOOLBAR_COORDINATOR = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/top/"
    "TopToolbarCoordinator.java"
)
TOOLBAR_TABLET_LAYOUT = Path(
    "chrome/browser/ui/android/toolbar/java/res/layout/toolbar_tablet.xml"
)
CONTROL_CONTAINER_LAYOUT = Path(
    "chrome/browser/ui/android/toolbar/java/res/layout/control_container.xml"
)
TABLET_XML_MARKER = "Helium: old-android uses one toolbar row in tablet layout."
TABLET_XML_REPLACEMENTS = (
    ('android:layout_marginTop="@dimen/tab_strip_height"', ""),
    ('android:minHeight="@dimen/control_container_height"', ""),
)
TABLET_RUNTIME_MARKER = "Helium: old-android tablet toolbar metrics."
TABLET_RUNTIME_OLD = """        mTabStripHeight = tabStripHeight;
        mTabStripTopPadding = topPadding;
"""
TABLET_RUNTIME_OLD_CALLS = (
    "mToolbar.getTop(),",
    "mToolbar.getBottom(),",
)
TABLET_RUNTIME_NEW = """        // Helium: old-android tablet toolbar metrics.
        boolean oldAndroidHideStrip =
                mToolbar instanceof ToolbarTablet
                        && (mToolbar.getTabStripHeight() == 0
                                || ((CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams())
                                                .anchorGravity
                                        == Gravity.TOP);
        mTabStripHeight = oldAndroidHideStrip ? 0 : tabStripHeight;
        mTabStripTopPadding = oldAndroidHideStrip ? 0 : topPadding;
        if (mToolbar instanceof ToolbarTablet) {
            Log.i(
                    TAG,
                    "tablet-height changed=%d effective=%d toolbar=%d..%d container=%d..%d",
                    tabStripHeight,
                    mTabStripHeight,
                    mToolbarView.getTop(),
                    mToolbarView.getBottom(),
                    getTop(),
                    getBottom());
        }
"""
TABLET_RUNTIME_LEGACY = """        // Helium: old-android tablet toolbar metrics.
        mTabStripHeight = 0;
        mTabStripTopPadding = 0;
        if (mToolbar instanceof ToolbarTablet) {
            Log.i(
                    TAG,
                    "tablet-height changed=%d effective=%d toolbar=%d..%d container=%d..%d",
                    tabStripHeight,
                    mTabStripHeight,
                    mToolbarView.getTop(),
                    mToolbarView.getBottom(),
                    getTop(),
                    getBottom());
        }
"""
TABLET_RUNTIME_DIAGNOSTIC_MARKER = "Helium: diagnose old-android tablet toolbar layout."
TABLET_RUNTIME_DIAGNOSTIC_OLD = """        if (!applyScrimOverlay) {
            setMinimumHeight(toolbarAndTabStripHeight + getToolbarHairlineHeight());
        }
"""
TABLET_RUNTIME_DIAGNOSTIC_NEW = """        if (!applyScrimOverlay) {
            setMinimumHeight(toolbarAndTabStripHeight + getToolbarHairlineHeight());
        }
        if (mToolbar instanceof ToolbarTablet) {
            // Helium: diagnose old-android tablet toolbar layout.
            CoordinatorLayout.LayoutParams toolbarParams =
                    (CoordinatorLayout.LayoutParams) mToolbarView.getLayoutParams();
            CoordinatorLayout.LayoutParams hairlineParams =
                    (CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams();
            Log.i(
                    TAG,
                    "Helium: diagnose old-android tablet toolbar layout. position=%s "
                            + "rawTab=%d effectiveTab=%d toolbar=%d..%d container=%d..%d "
                            + "toolbarTopMargin=%d hairlineTopMargin=%d hairlineAnchor=%d "
                            + "minHeight=%d visibility=%d",
                    hairlineParams.anchorGravity == Gravity.TOP ? "BOTTOM" : "TOP",
                    tabStripHeight,
                    mTabStripHeight,
                    mToolbarView.getTop(),
                    mToolbarView.getBottom(),
                    getTop(),
                    getBottom(),
                    toolbarParams.topMargin,
                    hairlineParams.topMargin,
                    hairlineParams.anchorGravity,
                    getMinimumHeight(),
                    getVisibility());
        }
"""
TABLET_BOTTOM_STRIP_MARKER = "Helium: remove tablet tab-strip space for old-android tablet toolbar."
TABLET_BOTTOM_STRIP_LEGACY_MARKER = "Helium: remove tablet tab-strip space for bottom toolbar."
TABLET_BOTTOM_STRIP_OLD = """        int toolbarViewTopMargin =
                ChromeFeatureList.sToolbarSnapshotRefactor.isEnabled() ? 0 : tabStripHeight;
        mutateToolbarLayoutParams().topMargin = toolbarViewTopMargin;

        int toolbarAndTabStripHeight = tabStripHeight + getToolbarHeight();
"""
TABLET_BOTTOM_STRIP_EFFECTIVE_TAIL = """        // Helium: keep the toolbar child directly below the independent tab strip layer.
        int toolbarViewTopMargin = 0;
        mutateToolbarLayoutParams().topMargin = toolbarViewTopMargin;

        // Old-android renders the tab strip in the compositor above this toolbar row.
        int toolbarAndTabStripHeight = effectiveTabStripHeight + getToolbarHeight();
"""
TABLET_BOTTOM_STRIP_STALE_TAIL = """        int toolbarAndTabStripHeight = effectiveTabStripHeight + getToolbarHeight();
"""
TABLET_BOTTOM_STRIP_LEGACY = """        // Helium: remove tablet tab-strip space for bottom toolbar.
        CoordinatorLayout.LayoutParams hairlineLayoutParams =
                (CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams();
        boolean bottomToolbar =
                mToolbar instanceof ToolbarTablet && hairlineLayoutParams.anchorGravity == Gravity.TOP;
        boolean tabletToolbar = bottomToolbar;
        int effectiveTabStripHeight = bottomToolbar ? 0 : tabStripHeight;
""" + TABLET_BOTTOM_STRIP_EFFECTIVE_TAIL
TABLET_BOTTOM_STRIP_UNCONDITIONAL = """        // Helium: remove tablet tab-strip space for old-android tablet toolbar.
        CoordinatorLayout.LayoutParams hairlineLayoutParams =
                (CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams();
        boolean tabletToolbar = mToolbar instanceof ToolbarTablet;
        int effectiveTabStripHeight = tabletToolbar ? 0 : tabStripHeight;
""" + TABLET_BOTTOM_STRIP_EFFECTIVE_TAIL
TABLET_BOTTOM_STRIP_NEW = """        // Helium: remove tablet tab-strip space for old-android tablet toolbar.
        CoordinatorLayout.LayoutParams hairlineLayoutParams =
                (CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams();
        boolean tabletToolbar =
                mToolbar instanceof ToolbarTablet
                        && (mToolbar.getTabStripHeight() == 0
                                || hairlineLayoutParams.anchorGravity == Gravity.TOP);
        int effectiveTabStripHeight = tabletToolbar ? 0 : tabStripHeight;
""" + TABLET_BOTTOM_STRIP_EFFECTIVE_TAIL
TABLET_BOTTOM_MEASURE_MARKER = "Helium: remeasure tablet bottom toolbar without tab-strip space."
TABLET_BOTTOM_MEASURE_OLD_ANDROID_MARKER = "Helium: remeasure old-android bottom toolbar as one row."
TABLET_BOTTOM_MEASURE_POSITION_AWARE_MARKER = "Helium: keep the Android container aligned with the compositor tab strip."
TABLET_BOTTOM_MEASURE_OLD = """        updateToolbarContainerTopMargin();

        // Run the measure pass once with the correct params already in place.
"""
TABLET_BOTTOM_MEASURE_LEGACY = """        // Helium: remeasure tablet bottom toolbar without tab-strip space.
        if (mToolbar instanceof ToolbarTablet
                && ((CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams()).anchorGravity
                        == Gravity.TOP) {
            mutateToolbarLayoutParams().topMargin = 0;
            setMinimumHeight(mToolbarLayoutHeight + getToolbarHairlineHeight());
        }
        updateToolbarContainerTopMargin();
"""
TABLET_BOTTOM_MEASURE_NEW = """        // Helium: remeasure tablet bottom toolbar without tab-strip space.
        if (mToolbar instanceof ToolbarTablet
                && (mToolbar.getTabStripHeight() == 0
                        || ((CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams())
                                        .anchorGravity
                                == Gravity.TOP)) {
            mutateToolbarLayoutParams().topMargin = 0;
            setMinimumHeight(mToolbarLayoutHeight + getToolbarHairlineHeight());
        }
        updateToolbarContainerTopMargin();
"""
TABLET_BOTTOM_CONTAINER_MARKER = "Helium: keep old-android tablet toolbar to one row in either position."
TABLET_BOTTOM_CONTAINER_LEGACY_MARKER = "Helium: keep tablet bottom toolbar container single-row."
TABLET_BOTTOM_CONTAINER_OLD = """        int tabStripHeight =
                ChromeFeatureList.sToolbarSnapshotRefactor.isEnabled() && mToolbar != null
                        ? mToolbar.getTabStripHeight()
                        : 0;
"""
TABLET_BOTTOM_CONTAINER_UNCONDITIONAL = """        // Helium: keep old-android tablet toolbar to one row in either position.
        boolean oldAndroidTabletToolbar = mToolbar instanceof ToolbarTablet;
        int tabStripHeight =
                ChromeFeatureList.sToolbarSnapshotRefactor.isEnabled() && mToolbar != null
                                && !oldAndroidTabletToolbar
                        ? mToolbar.getTabStripHeight()
                        : 0;
"""
TABLET_BOTTOM_CONTAINER_NEW = """        // Helium: keep old-android tablet toolbar to one row in either position.
        boolean oldAndroidTabletToolbar =
                mToolbar instanceof ToolbarTablet
                        && (mToolbar.getTabStripHeight() == 0
                                || (mToolbarHairline != null
                                        && ((CoordinatorLayout.LayoutParams) mToolbarHairline
                                                                .getLayoutParams())
                                                        .anchorGravity
                                                == Gravity.TOP));
        int tabStripHeight =
                ChromeFeatureList.sToolbarSnapshotRefactor.isEnabled() && mToolbar != null
                                && !oldAndroidTabletToolbar
                        ? mToolbar.getTabStripHeight()
                        : 0;
"""
TABLET_BOTTOM_CONTAINER_LEGACY = """        // Helium: keep tablet bottom toolbar container single-row.
        boolean bottomTabletToolbar =
                mToolbar instanceof ToolbarTablet
                        && mToolbarHairline != null
                        && ((CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams()).anchorGravity
                                == Gravity.TOP;
        int tabStripHeight =
                ChromeFeatureList.sToolbarSnapshotRefactor.isEnabled() && mToolbar != null
                                && !bottomTabletToolbar
                        ? mToolbar.getTabStripHeight()
                        : 0;
"""
TRANSITION_MARKER = "Helium: preserve old-android tablet row height after toolbar transition."
TRANSITION_LEGACY_MARKER = "Helium: preserve tablet row height after toolbar transition."
TRANSITION_OLD = """                            int minHeight =
                                    mToolbar.getTabStripHeight()
                                            + getToolbarHeight()
                                            + getToolbarHairlineHeight();
"""
TRANSITION_UNCONDITIONAL = """                            // Helium: preserve old-android tablet row height after toolbar transition.
                            boolean oldAndroidTabletToolbar =
                                    mToolbar instanceof ToolbarTablet;
                            int minHeight =
                                    (oldAndroidTabletToolbar ? 0 : mToolbar.getTabStripHeight())
                                            + getToolbarHeight()
                                            + getToolbarHairlineHeight();
"""
TRANSITION_NEW = """                            // Helium: preserve old-android tablet row height after toolbar transition.
                            boolean oldAndroidTabletToolbar =
                                    mToolbar instanceof ToolbarTablet
                                            && (mToolbar.getTabStripHeight() == 0
                                                    || (mToolbarHairline != null
                                                            && ((CoordinatorLayout.LayoutParams)
                                                                                    mToolbarHairline
                                                                                            .getLayoutParams())
                                                                            .anchorGravity
                                                                    == Gravity.TOP));
                            int minHeight =
                                    (oldAndroidTabletToolbar ? 0 : mToolbar.getTabStripHeight())
                                            + getToolbarHeight()
                                            + getToolbarHairlineHeight();
"""
TRANSITION_LEGACY = """                            // Helium: preserve tablet row height after toolbar transition.
                            boolean bottomTabletToolbar =
                                    mToolbar instanceof ToolbarTablet
                                            && mToolbarHairline != null
                                            && ((CoordinatorLayout.LayoutParams) mToolbarHairline
                                                                    .getLayoutParams())
                                                            .anchorGravity
                                                    == Gravity.TOP;
                            int minHeight =
                                    (bottomTabletToolbar ? 0 : mToolbar.getTabStripHeight())
                                            + getToolbarHeight()
                                            + getToolbarHairlineHeight();
"""
# An earlier build forced the toolbar omnibox onto the native NTP. The home page is supposed to
# keep it hidden and spread the buttons instead, so restore the original delegate lookup.
NTP_FORCED_OMNIBOX = """    @VisibleForTesting
    boolean isLocationBarShownInNtp() {
        // Helium: keep the toolbar omnibox visible on the native NTP. The default home page
        // used the page's fake search box instead, which left the toolbar without an address
        // bar, while extension-provided home pages showed one.
        return false;
    }
"""
NTP_ORIGINAL_OMNIBOX = """    @VisibleForTesting
    boolean isLocationBarShownInNtp() {
        return getToolbarDataProvider().getNewTabPageDelegate().isLocationBarShown();
    }
"""
METHOD_ANCHOR = "    private void adjustBackgroundForSuggestions() {\n"
GUARD = """        // Helium: desktop-mode activity recreation can briefly leave this view attached
        // with LinearLayout.LayoutParams before it returns to its FrameLayout holder.
        if (!(getLayoutParams() instanceof FrameLayout.LayoutParams)) {
            return;
        }

"""
MARKER = "Helium: desktop-mode activity recreation can briefly leave this view attached"
TOOLBAR_MARKER = "Helium: skip transient desktop-mode toolbar layout parameters"
TOOLBAR_PROGRESS_ANCHOR = """            CoordinatorLayout.LayoutParams progressBarParams =
                    (CoordinatorLayout.LayoutParams) progressBarStub.getLayoutParams();
            progressBarParams.gravity = Gravity.BOTTOM;
            progressBarStub.setLayoutParams(progressBarParams);
"""
TOOLBAR_PROGRESS_OLD_GUARD = """            if (!(progressBarStub.getLayoutParams() instanceof CoordinatorLayout.LayoutParams)) {
                return;
            }
            // Helium: skip transient desktop-mode toolbar layout parameters.
            CoordinatorLayout.LayoutParams progressBarParams =
                    (CoordinatorLayout.LayoutParams) progressBarStub.getLayoutParams();
            progressBarParams.gravity = Gravity.BOTTOM;
            progressBarStub.setLayoutParams(progressBarParams);
"""
TOOLBAR_PROGRESS_GUARD = """            // Helium: skip transient desktop-mode toolbar layout parameters.
            if (progressBarStub.getLayoutParams() instanceof CoordinatorLayout.LayoutParams) {
                CoordinatorLayout.LayoutParams progressBarParams =
                        (CoordinatorLayout.LayoutParams) progressBarStub.getLayoutParams();
                progressBarParams.gravity = Gravity.BOTTOM;
                progressBarStub.setLayoutParams(progressBarParams);
            }
"""
TOOLBAR_MARGIN_ANCHOR = """        final ViewGroup.MarginLayoutParams layoutParams =
                ((ViewGroup.MarginLayoutParams) mControlContainer.getLayoutParams());
"""
TOOLBAR_MARGIN_GUARD = """        if (!(mControlContainer.getLayoutParams() instanceof ViewGroup.MarginLayoutParams)) {
            return;
        }
        final ViewGroup.MarginLayoutParams layoutParams =
                ((ViewGroup.MarginLayoutParams) mControlContainer.getLayoutParams());
"""
TOOLBAR_TABLET_MARGIN_MARKER = "Helium: skip transient desktop-mode toolbar-tablet layout parameters"
TOOLBAR_TABLET_MARGIN_ANCHOR = """        var lp = (ViewGroup.MarginLayoutParams) toolbarTabletLayout.getLayoutParams();
"""
TOOLBAR_TABLET_MARGIN_GUARD = """        // Helium: skip transient desktop-mode toolbar-tablet layout parameters.
        if (!(toolbarTabletLayout.getLayoutParams() instanceof ViewGroup.MarginLayoutParams)) {
            return;
        }
        var lp = (ViewGroup.MarginLayoutParams) toolbarTabletLayout.getLayoutParams();
"""
TOP_TOOLBAR_MARGIN_MARKER = "Helium: keep old-android top toolbar child adjacent to tab strip."
TOP_TOOLBAR_MARGIN_OLD = "mControlContainer.mutateToolbarLayoutParams().topMargin = getTabStripHeight();"
TOP_TOOLBAR_MARGIN_NEW = "mControlContainer.mutateToolbarLayoutParams().topMargin = 0;"
def patch_source(root: Path) -> bool:
    path = root / LOCATION_BAR_TABLET
    toolbar_path = root / TOOLBAR_MANAGER
    toolbar_phone_path = root / TOOLBAR_PHONE
    toolbar_control_container_path = root / TOOLBAR_CONTROL_CONTAINER
    top_toolbar_coordinator_path = root / TOP_TOOLBAR_COORDINATOR
    toolbar_tablet_layout_path = root / TOOLBAR_TABLET_LAYOUT
    control_container_layout_path = root / CONTROL_CONTAINER_LAYOUT
    for expected in (
        path,
        toolbar_path,
        toolbar_phone_path,
        toolbar_control_container_path,
        top_toolbar_coordinator_path,
        toolbar_tablet_layout_path,
        control_container_layout_path,
    ):
        if not expected.is_file():
            raise SystemExit(f"Expected Chromium file not found: {expected}")

    tablet_layout_text = toolbar_tablet_layout_path.read_text(encoding="utf-8")
    control_layout_text = control_container_layout_path.read_text(encoding="utf-8")
    original_tablet_layout_text = tablet_layout_text
    original_control_layout_text = control_layout_text
    changed = False
    bad_marker = "<!-- " + TABLET_XML_MARKER + " -->\n"
    if tablet_layout_text.startswith(bad_marker):
        tablet_layout_text = tablet_layout_text[len(bad_marker):]
    if control_layout_text.startswith(bad_marker):
        control_layout_text = control_layout_text[len(bad_marker):]
    for old, new in TABLET_XML_REPLACEMENTS:
        tablet_layout_text = tablet_layout_text.replace(old, new)
        control_layout_text = control_layout_text.replace(old, new)
    xml_declaration = '<?xml version="1.0" encoding="utf-8"?>'
    if TABLET_XML_MARKER not in tablet_layout_text:
        tablet_layout_text = tablet_layout_text.replace(
            xml_declaration,
            xml_declaration + "\n<!-- " + TABLET_XML_MARKER + " -->",
            1,
        )
    if TABLET_XML_MARKER not in control_layout_text:
        control_layout_text = control_layout_text.replace(
            xml_declaration,
            xml_declaration + "\n<!-- " + TABLET_XML_MARKER + " -->",
            1,
        )
    if tablet_layout_text != original_tablet_layout_text:
        toolbar_tablet_layout_path.write_text(tablet_layout_text, encoding="utf-8")
        changed = True
    if control_layout_text != original_control_layout_text:
        control_container_layout_path.write_text(control_layout_text, encoding="utf-8")
        changed = True

    text = path.read_text(encoding="utf-8")
    if MARKER not in text:
        if text.count(METHOD_ANCHOR) != 1:
            raise SystemExit(f"Expected one LocationBarTablet anchor in {path}")
        text = text.replace(METHOD_ANCHOR, METHOD_ANCHOR + GUARD, 1)
        path.write_text(text, encoding="utf-8")
        changed = True

    container_text = toolbar_control_container_path.read_text(encoding="utf-8")
    container_changed = False
    if any(old_call in container_text for old_call in TABLET_RUNTIME_OLD_CALLS):
        container_text = container_text.replace("mToolbar.getTop(),", "mToolbarView.getTop(),")
        container_text = container_text.replace("mToolbar.getBottom(),", "mToolbarView.getBottom(),")
        container_changed = True
    if TABLET_RUNTIME_LEGACY in container_text:
        container_text = container_text.replace(TABLET_RUNTIME_LEGACY, TABLET_RUNTIME_NEW, 1)
        container_changed = True
    elif TABLET_RUNTIME_MARKER not in container_text:
        if TABLET_RUNTIME_OLD not in container_text:
            raise SystemExit(f"Expected tablet runtime metrics anchor in {toolbar_control_container_path}")
        container_text = container_text.replace(TABLET_RUNTIME_OLD, TABLET_RUNTIME_NEW, 1)
        container_changed = True
    if TABLET_RUNTIME_DIAGNOSTIC_MARKER not in container_text:
        if TABLET_RUNTIME_DIAGNOSTIC_OLD in container_text:
            container_text = container_text.replace(
                TABLET_RUNTIME_DIAGNOSTIC_OLD, TABLET_RUNTIME_DIAGNOSTIC_NEW, 1
            )
            container_changed = True
    if container_changed:
        toolbar_control_container_path.write_text(container_text, encoding="utf-8")
        changed = True

    top_toolbar_text = top_toolbar_coordinator_path.read_text(encoding="utf-8")
    if TOP_TOOLBAR_MARGIN_MARKER not in top_toolbar_text and TOP_TOOLBAR_MARGIN_OLD in top_toolbar_text:
        top_toolbar_text = top_toolbar_text.replace(
            TOP_TOOLBAR_MARGIN_OLD,
            "// " + TOP_TOOLBAR_MARGIN_MARKER + "\n                " + TOP_TOOLBAR_MARGIN_NEW,
            1,
        )
        top_toolbar_coordinator_path.write_text(top_toolbar_text, encoding="utf-8")
        changed = True

    toolbar_text = toolbar_path.read_text(encoding="utf-8")
    unguarded_toolbar_text = toolbar_text.replace(TOOLBAR_TABLET_MARGIN_GUARD, "")
    toolbar_tablet_margin_count = unguarded_toolbar_text.count(TOOLBAR_TABLET_MARGIN_ANCHOR)
    if toolbar_tablet_margin_count:
        if toolbar_tablet_margin_count != 2:
            raise SystemExit(
                f"Expected two ToolbarManager toolbar-tablet margin anchors in {toolbar_path}, "
                f"found {toolbar_tablet_margin_count}"
            )
        toolbar_text = toolbar_text.replace(
            TOOLBAR_TABLET_MARGIN_ANCHOR, TOOLBAR_TABLET_MARGIN_GUARD
        )
        changed = True

    if toolbar_text.count(TOOLBAR_PROGRESS_OLD_GUARD) == 1:
        toolbar_text = toolbar_text.replace(
            TOOLBAR_PROGRESS_OLD_GUARD, TOOLBAR_PROGRESS_GUARD, 1
        )
        if toolbar_text.count(TOOLBAR_MARGIN_ANCHOR) != 1:
            raise SystemExit(f"Expected one ToolbarManager margin anchor in {toolbar_path}")
        toolbar_text = toolbar_text.replace(TOOLBAR_MARGIN_ANCHOR, TOOLBAR_MARGIN_GUARD, 1)
        toolbar_path.write_text(toolbar_text, encoding="utf-8")
        changed = True
    elif TOOLBAR_MARKER not in toolbar_text:
        if toolbar_text.count(TOOLBAR_PROGRESS_ANCHOR) != 1:
            raise SystemExit(f"Expected one ToolbarManager progress-bar anchor in {toolbar_path}")
        if toolbar_text.count(TOOLBAR_MARGIN_ANCHOR) != 1:
            raise SystemExit(f"Expected one ToolbarManager margin anchor in {toolbar_path}")
        toolbar_text = toolbar_text.replace(
            TOOLBAR_PROGRESS_ANCHOR, TOOLBAR_PROGRESS_GUARD, 1
        )
        toolbar_text = toolbar_text.replace(TOOLBAR_MARGIN_ANCHOR, TOOLBAR_MARGIN_GUARD, 1)
        changed = True

    if changed:
        toolbar_path.write_text(toolbar_text, encoding="utf-8")

    phone_text = toolbar_phone_path.read_text(encoding="utf-8")
    if NTP_FORCED_OMNIBOX in phone_text:
        phone_text = phone_text.replace(NTP_FORCED_OMNIBOX, NTP_ORIGINAL_OMNIBOX, 1)
        toolbar_phone_path.write_text(phone_text, encoding="utf-8")
        changed = True

    container_text = toolbar_control_container_path.read_text(encoding="utf-8")
    container_tail_changed = False
    if TABLET_BOTTOM_STRIP_EFFECTIVE_TAIL * 2 in container_text:
        container_text = container_text.replace(
            TABLET_BOTTOM_STRIP_EFFECTIVE_TAIL * 2,
            TABLET_BOTTOM_STRIP_EFFECTIVE_TAIL,
        )
        container_tail_changed = True
    if TABLET_BOTTOM_STRIP_STALE_TAIL in container_text:
        container_text = container_text.replace(
            TABLET_BOTTOM_STRIP_STALE_TAIL,
            TABLET_BOTTOM_STRIP_EFFECTIVE_TAIL,
            1,
        )
        container_tail_changed = True
    if TABLET_BOTTOM_STRIP_LEGACY_MARKER in container_text:
        if TABLET_BOTTOM_STRIP_LEGACY in container_text:
            container_text = container_text.replace(
                TABLET_BOTTOM_STRIP_LEGACY, TABLET_BOTTOM_STRIP_NEW, 1
            )
            container_tail_changed = True
        else:
            legacy_head = TABLET_BOTTOM_STRIP_LEGACY[: -len(TABLET_BOTTOM_STRIP_EFFECTIVE_TAIL)]
            if legacy_head in container_text:
                container_text = container_text.replace(
                    legacy_head,
                    TABLET_BOTTOM_STRIP_NEW[: -len(TABLET_BOTTOM_STRIP_EFFECTIVE_TAIL)],
                    1,
                )
                container_tail_changed = True
    if TABLET_BOTTOM_STRIP_UNCONDITIONAL in container_text:
        container_text = container_text.replace(
            TABLET_BOTTOM_STRIP_UNCONDITIONAL, TABLET_BOTTOM_STRIP_NEW, 1
        )
        container_tail_changed = True
    if TABLET_BOTTOM_STRIP_MARKER not in container_text:
        if TABLET_BOTTOM_STRIP_OLD not in container_text:
            raise SystemExit(
                f"Expected tablet bottom-toolbar height anchor in {toolbar_control_container_path}"
            )
        container_text = container_text.replace(
            TABLET_BOTTOM_STRIP_OLD, TABLET_BOTTOM_STRIP_NEW, 1
        )
        container_tail_changed = True
    if TABLET_BOTTOM_MEASURE_LEGACY in container_text:
        container_text = container_text.replace(
            TABLET_BOTTOM_MEASURE_LEGACY, TABLET_BOTTOM_MEASURE_NEW, 1
        )
        container_tail_changed = True
    elif (
        TABLET_BOTTOM_MEASURE_MARKER not in container_text
        and TABLET_BOTTOM_MEASURE_OLD_ANDROID_MARKER not in container_text
        and TABLET_BOTTOM_MEASURE_POSITION_AWARE_MARKER not in container_text
    ):
        if TABLET_BOTTOM_MEASURE_OLD not in container_text:
            raise SystemExit(
                f"Expected tablet bottom-toolbar measure anchor in {toolbar_control_container_path}"
            )
        container_text = container_text.replace(
            TABLET_BOTTOM_MEASURE_OLD, TABLET_BOTTOM_MEASURE_NEW, 1
        )
        container_tail_changed = True
    if TABLET_BOTTOM_CONTAINER_LEGACY_MARKER in container_text:
        container_text = container_text.replace(
            TABLET_BOTTOM_CONTAINER_LEGACY, TABLET_BOTTOM_CONTAINER_NEW, 1
        )
        container_tail_changed = True
    if TABLET_BOTTOM_CONTAINER_UNCONDITIONAL in container_text:
        container_text = container_text.replace(
            TABLET_BOTTOM_CONTAINER_UNCONDITIONAL, TABLET_BOTTOM_CONTAINER_NEW, 1
        )
        container_tail_changed = True
    if TABLET_BOTTOM_CONTAINER_MARKER not in container_text:
        if TABLET_BOTTOM_CONTAINER_OLD not in container_text:
            raise SystemExit(
                f"Expected tablet bottom-toolbar container anchor in {toolbar_control_container_path}"
            )
        container_text = container_text.replace(
            TABLET_BOTTOM_CONTAINER_OLD, TABLET_BOTTOM_CONTAINER_NEW, 1
        )
        container_tail_changed = True
    if TRANSITION_LEGACY_MARKER in container_text:
        container_text = container_text.replace(TRANSITION_LEGACY, TRANSITION_NEW, 1)
        container_tail_changed = True
    if TRANSITION_UNCONDITIONAL in container_text:
        container_text = container_text.replace(TRANSITION_UNCONDITIONAL, TRANSITION_NEW, 1)
        container_tail_changed = True
    if TRANSITION_MARKER not in container_text:
        if TRANSITION_OLD not in container_text:
            raise SystemExit(
                f"Expected tablet transition height anchor in {toolbar_control_container_path}"
            )
        container_text = container_text.replace(TRANSITION_OLD, TRANSITION_NEW, 1)
        container_tail_changed = True
    # Final normalization for reused source trees: keep one bottom toolbar height block.
    height_method_start = container_text.find("    public void onHeightChanged(")
    height_block_start = container_text.find(
        "        // Helium: remove tablet tab-strip space for old-android tablet toolbar.",
        height_method_start,
    )
    height_block_end = container_text.find(
        "        if (!applyScrimOverlay) {", height_block_start,
    )
    if height_method_start >= 0 and height_block_start >= 0 and height_block_end > height_block_start:
        normalized_block = TABLET_BOTTOM_STRIP_NEW.rstrip() + "\n"
        container_text = (
            container_text[:height_block_start]
            + normalized_block
            + container_text[height_block_end:]
        )
        container_tail_changed = True
    if container_tail_changed:
        toolbar_control_container_path.write_text(container_text, encoding="utf-8")
        changed = True

    return changed


if __name__ == "__main__":
    source_root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    changed = patch_source(source_root)
    print(
        "Patched old-android LocationBarTablet layout guard"
        if changed
        else "Old-android LocationBarTablet layout guard already patched"
    )
