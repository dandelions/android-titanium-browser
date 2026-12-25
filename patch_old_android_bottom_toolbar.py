#!/usr/bin/env python3
from pathlib import Path
"""Keep the address bar as the only bottom toolbar on old-android.

The AndroidBottomBar feature is a separate action bar. Enabling it together with
ToolbarPositionController creates two stacked rows when the address bar is moved
to the bottom, so old-android keeps that feature disabled and uses the address
bar position setting for the single toolbar row.
"""
import os
import re
import sys

FEATURE_LIST = "chrome/browser/flags/android/chrome_feature_list.cc"
LEGACY_ENABLE_MARKER = "Helium: bottom bar legacy enable path"
FEATURE_OLD = "BASE_FEATURE(kAndroidBottomBar, base::FEATURE_DISABLED_BY_DEFAULT);"
FEATURE_NEW = """// Helium: keep the separate Android bottom bar disabled; the address bar
// position setting owns the single toolbar row on old-android.
BASE_FEATURE(kAndroidBottomBar, base::FEATURE_DISABLED_BY_DEFAULT);"""
FEATURE_MARKER = "Helium: keep the separate Android bottom bar disabled"
LEGACY_FEATURE_MARKER = "Helium: the bottom toolbar must be available"
APPLICATION_VIEWPORT_INSET_MARKER = "Helium: reserve bottom toolbar space for web contents."
APPLICATION_VIEWPORT_INSET_FIELD = """    // Helium: reserve bottom toolbar space for web contents.
    private final SettableNonNullObservableSupplier<Integer>
            mBottomToolbarApplicationInsetSupplier = ObservableSuppliers.createNonNull(0);
"""
APPLICATION_VIEWPORT_INSET_INIT = """        mWindowAndroid
                .getApplicationBottomInsetTracker()
                .setBottomSheetInsetSupplier(mBottomToolbarApplicationInsetSupplier);
        updateBottomToolbarApplicationInset();
"""
APPLICATION_VIEWPORT_INSET_METHOD = """    private void updateBottomToolbarApplicationInset() {
        boolean hideTabStrip =
                ContextUtils.getAppSharedPreferences().getBoolean("hide_desktop_tab_strip", false);
        int inset =
                mBrowserControlsSizer.getControlsPosition() == ControlsPosition.BOTTOM
                                && !hideTabStrip
                        ? mToolbarLayout.getTabStripHeightFromResource()
                        : 0;
        mBottomToolbarApplicationInsetSupplier.set(inset);
    }

"""
APPLICATION_VIEWPORT_INSET_INIT_ANCHOR = "        mBrowserControlsSizer = controlsSizer;\n"
APPLICATION_VIEWPORT_INSET_POSITION_METHOD = (
    "                    public void onControlsPositionChanged(@ControlsPosition int controlsPosition) {\n"
)
APPLICATION_VIEWPORT_INSET_HEIGHT_CALLBACK = """                    @Override
                    public void onBottomControlsHeightChanged(
                            int bottomControlsHeight, int bottomControlsMinHeight) {
                        updateBottomToolbarApplicationInset();
                    }

"""

JAVA_FEATURE_LIST = (
    "chrome/browser/flags/android/java/src/org/chromium/chrome/browser/flags/"
    "ChromeFeatureList.java"
)
JAVA_FLAG_OLD = """    public static final CachedFlag sAndroidBottomBar =
            newCachedFlag(ANDROID_BOTTOM_BAR, false, /* defaultValueInTests= */ true);
"""
JAVA_FLAG_NEW = """    // Helium: keep the separate Android bottom bar disabled.
    public static final CachedFlag sAndroidBottomBar =
            newCachedFlag(ANDROID_BOTTOM_BAR, false, /* defaultValueInTests= */ true);
"""
JAVA_FLAG_MARKER = "Helium: keep the separate Android bottom bar disabled"
LEGACY_JAVA_FLAG = "newCachedFlag(ANDROID_BOTTOM_BAR, true, /* defaultValueInTests= */ true);"

DEFAULT_USER_ENABLED_OLD = (
    'newBooleanCachedFeatureParam(ANDROID_BOTTOM_BAR, "default_user_enabled", true);'
)
DEFAULT_USER_ENABLED_NEW = (
    '// Helium: keep the address bar and navigation controls on one row by default.\n'
    '            newBooleanCachedFeatureParam(ANDROID_BOTTOM_BAR, "default_user_enabled", false);'
)
DEFAULT_USER_ENABLED_MARKER = "Helium: keep the address bar and navigation controls on one row by default."
DEFAULT_USER_ENABLED_PATH = (
    "chrome/browser/flags/android/java/src/org/chromium/chrome/browser/flags/"
    "ChromeFeatureList.java"
)

CONFIG_UTILS = (
    "chrome/browser/ui/android/bottombar/java/src/org/chromium/chrome/browser/ui/"
    "bottombar/BottomBarConfigUtils.java"
)
CHROME_TABBED_ACTIVITY = "chrome/android/java/src/org/chromium/chrome/browser/ChromeTabbedActivity.java"
TOOLBAR_MANAGER = "chrome/android/java/src/org/chromium/chrome/browser/toolbar/ToolbarManager.java"
TOOLBAR_MANAGER_CONTEXT_IMPORT = "import org.chromium.base.ContextUtils;\n"
TOOLBAR_POSITION_CONTROLLER = (
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/"
    "ToolbarPositionController.java"
)
POSITION_LAYOUT_MARKER = "Helium: repair stale toolbar position layout."
POSITION_LAYOUT_OLD = """        if (newControlsPosition == mCurrentPosition.get()) return;

        int newTopHeight;
"""
POSITION_LAYOUT_NEW = """        // Helium: repair stale toolbar position layout.
        boolean layoutMatchesPosition =
                (mControlContainer.mutateLayoutParams().gravity & Gravity.VERTICAL_GRAVITY_MASK)
                                == (newControlsPosition == ControlsPosition.TOP
                                        ? Gravity.TOP
                                        : Gravity.BOTTOM)
                        && mControlContainer.mutateHairlineLayoutParams().anchorGravity
                                == (newControlsPosition == ControlsPosition.TOP
                                        ? Gravity.BOTTOM
                                        : Gravity.TOP);
        boolean browserControlsPositionMatches =
                mBrowserControlsSizer.getControlsPosition() == newControlsPosition;
        boolean browserControlsHeightMatches =
                mBrowserControlsSizer.getBottomControlsHeight()
                        == mBottomControlsStacker.getTotalHeight();
        if (newControlsPosition == mCurrentPosition.get()
                && layoutMatchesPosition
                && browserControlsPositionMatches
                && browserControlsHeightMatches) return;

        int controlContainerHeight = mControlContainer.getToolbarHeight();
        int newTopHeight;
        int oldAndroidTabStripHeight =
                mTopControlsStacker.getHeightFromLayerToTop(TopControlType.TOOLBAR);
        if (newControlsPosition == ControlsPosition.TOP) {
            newTopHeight = oldAndroidTabStripHeight + controlContainerHeight;
        } else {
            newTopHeight = 0;
        }
"""
POSITION_REQUEST_LAYOUT_OLD = """        mBottomControlsStacker.updateLayerVisibilitiesAndSizes();
        mControlContainer.getView().requestLayout();
"""
POSITION_REQUEST_LAYOUT_NEW = """        mBottomControlsStacker.updateLayerVisibilitiesAndSizes();
        if (mControlContainer.getView().isInLayout()) {
            mControlContainer.getView().post(mControlContainer.getView()::requestLayout);
        } else {
            mControlContainer.getView().requestLayout();
        }
"""
POSITION_DIAGNOSTIC_MARKER = "Helium: diagnose old-android toolbar position layout."
BOTTOM_LAYER_HEIGHT_MARKER = "Helium: keep bottom toolbar layer height to one row."
BOTTOM_LAYER_HEIGHT_OLD = """                    @Override
                    public int getHeight() {
                        return mControlContainerHeight;
                    }
"""
BOTTOM_LAYER_HEIGHT_NEW = """                    @Override
                    public int getHeight() {
                        if (mCurrentPosition.get() == ControlsPosition.BOTTOM) {
                            // Helium: keep bottom toolbar layer height to one row.
                            return mControlContainer.getToolbarHeight() + mHairlineHeight;
                        }
                        return mControlContainerHeight;
                    }
"""
POSITION_DIAGNOSTIC_OLD = """        int controlContainerHeight = mControlContainer.getToolbarHeight();
"""
POSITION_DIAGNOSTIC_NEW = """        // Helium: diagnose old-android toolbar position layout.
        View positionView = mControlContainer.getView();
        LayoutParams positionLayoutParams = mControlContainer.mutateLayoutParams();
        CoordinatorLayout.LayoutParams positionHairlineParams =
                mControlContainer.mutateHairlineLayoutParams();
        Log.i(
                TAG,
                "old-android position target="
                        + (newControlsPosition == ControlsPosition.BOTTOM ? "BOTTOM" : "TOP")
                        + " current="
                        + mCurrentPosition.get()
                        + " browser="
                        + mBrowserControlsSizer.getControlsPosition()
                        + " view="
                        + positionView.getLeft()
                        + ","
                        + positionView.getTop()
                        + ".."
                        + positionView.getRight()
                        + ","
                        + positionView.getBottom()
                        + " visibility="
                        + positionView.getVisibility()
                        + " gravity="
                        + positionLayoutParams.gravity
                        + " topMargin="
                        + positionLayoutParams.topMargin
                        + " bottomMargin="
                        + positionLayoutParams.bottomMargin
                        + " hairlineAnchor="
                        + positionHairlineParams.anchorGravity
                        + " hairlineGravity="
                        + positionHairlineParams.gravity
                        + " topHeight="
                        + mBrowserControlsSizer.getTopControlsHeight()
                        + " bottomHeight="
                        + mBrowserControlsSizer.getBottomControlsHeight()
                        + " bottomLayer="
                        + mBottomControlsStacker.getTotalHeight());
"""
POSITION_DIAGNOSTIC_AFTER_OLD = """        toolbarLayoutParams.bottomMargin =
                newControlsPosition == ControlsPosition.BOTTOM ? 0 : mHairlineHeight;

        // Set that the bottom omnibox has been used at least once now.
"""
POSITION_DIAGNOSTIC_AFTER_NEW = """        toolbarLayoutParams.bottomMargin =
                newControlsPosition == ControlsPosition.BOTTOM ? 0 : mHairlineHeight;

        org.chromium.chrome.browser.toolbar.ToolbarLayoutFileLogger.append(
                "position result target=" + newControlsPosition
                        + " controlHeight=" + controlContainerHeight
                        + " newTopHeight=" + newTopHeight
                        + " heightAboveToolbar=" + heightAboveToolbar
                        + " containerTop=" + positionView.getTop()
                        + " containerBottom=" + positionView.getBottom()
                        + " containerTopMargin=" + positionLayoutParams.topMargin
                        + " toolbarTopMargin=" + toolbarLayoutParams.topMargin
                        + " toolbarBottomMargin=" + toolbarLayoutParams.bottomMargin
                        + " hairlineTopMargin=" + positionHairlineParams.topMargin
                        + " hairlineBottomMargin=" + positionHairlineParams.bottomMargin);

        Log.i(
                TAG,
                "old-android position applied target="
                        + (newControlsPosition == ControlsPosition.BOTTOM ? "BOTTOM" : "TOP")
                        + " view="
                        + positionView.getLeft()
                        + ","
                        + positionView.getTop()
                        + ".."
                        + positionView.getRight()
                        + ","
                        + positionView.getBottom()
                        + " visibility="
                        + positionView.getVisibility()
                        + " gravity="
                        + positionLayoutParams.gravity
                        + " topMargin="
                        + positionLayoutParams.topMargin
                        + " bottomMargin="
                        + positionLayoutParams.bottomMargin
                        + " hairlineAnchor="
                        + positionHairlineParams.anchorGravity
                        + " hairlineGravity="
                        + positionHairlineParams.gravity
                        + " toolbarTopMargin="
                        + toolbarLayoutParams.topMargin
                        + " toolbarBottomMargin="
                        + toolbarLayoutParams.bottomMargin);

        // Set that the bottom omnibox has been used at least once now.
"""
POSITION_CAPTURE_MARKER = "Helium: capture bottom toolbar after position layout."
POSITION_CAPTURE_OLD = """        } else {
            maybeForceBottomToolbarLayoutUpdateAndCapture(ntpShowing);

            newTopHeight = mBrowserControlsSizer.getTopControlsHeight() - controlContainerHeight;
"""
POSITION_CAPTURE_NEW = """        } else {
            newTopHeight = mBrowserControlsSizer.getTopControlsHeight() - controlContainerHeight;
"""
POSITION_CAPTURE_INSERT_OLD = """        toolbarLayoutParams.bottomMargin =
                newControlsPosition == ControlsPosition.BOTTOM ? 0 : mHairlineHeight;

        // Set that the bottom omnibox has been used at least once now.
"""
POSITION_CAPTURE_INSERT_NEW = """        toolbarLayoutParams.bottomMargin =
                newControlsPosition == ControlsPosition.BOTTOM ? 0 : mHairlineHeight;

        // Helium: capture bottom toolbar after position layout.
        if (newControlsPosition == ControlsPosition.BOTTOM) {
            maybeForceBottomToolbarLayoutUpdateAndCapture(ntpShowing);
        }

        // Set that the bottom omnibox has been used at least once now.
"""
ENABLE_BOTTOM_CONTROLS_MARKER = "Helium: keep the address bar as the only old-android bottom control."
ENABLE_BOTTOM_CONTROLS_START = "    public void enableBottomControls() {\n"
ENABLE_BOTTOM_CONTROLS_END = "    /**\n     * Shows the bottom bar's startup promo, if any:"
ENABLE_BOTTOM_CONTROLS_REPLACEMENT = """    public void enableBottomControls() {
        // Helium: keep the address bar as the only old-android bottom control.
        // The tab-group bottom controls add a second 40dp layer below the 56dp address bar.
    }
"""
ENABLE_BOTTOM_CONTROLS_PREVIOUS = """    public void enableBottomControls() {
        // Helium: keep tab-group UI initialization while the separate bottom bar stays disabled.
        enableTabGroupUiControls();
    }
"""
ENABLE_BOTTOM_CONTROLS_OLD = """    public void enableBottomControls() {
        // Helium: old-android uses the address bar as the only toolbar row.
    }
"""
LEGACY_ENABLE_BOTTOM_CONTROLS_REPLACEMENT = ENABLE_BOTTOM_CONTROLS_REPLACEMENT
BOTTOM_BAR_HOST_METHOD_MARKER = "Helium: old-android uses the address bar as the only bottom toolbar."
BOTTOM_BAR_HOST_METHOD_OLD = """    private @Nullable BottomBarHostManager getBottomBarHostManager() {
        if (mBottomBarHostManager == null && BottomBarConfigUtils.isBottomBarEnabled(this)) {
            mBottomBarHostManager = new BottomBarHostManager();
        }
        return mBottomBarHostManager;
    }
"""
BOTTOM_BAR_HOST_METHOD_NEW = """    private @Nullable BottomBarHostManager getBottomBarHostManager() {
        android.util.Log.i(
                "HeliumBottomBar",
                "old-android bottom-host requested existing="
                        + (mBottomBarHostManager != null)
                        + " feature="
                        + BottomBarConfigUtils.isBottomBarEnabled(this)
                        + " result=null");
        // Helium: old-android uses the address bar as the only bottom toolbar.
        return null;
    }
"""
BOTTOM_BAR_HOST_LEGACY_LOG = """        android.util.Log.i(
                "HeliumBottomBar",
                "old-android bottom-host requested existing=%b feature=%b result=null",
                mBottomBarHostManager != null,
                BottomBarConfigUtils.isBottomBarEnabled(this));"""
ELIGIBLE_OLD = """        return !DeviceFormFactor.isNonMultiDisplayContextOnTablet(context)
                && !DeviceInfo.isAutomotive()
                && ChromeFeatureList.sAndroidBottomBar.isEnabled();
"""
ELIGIBLE_NEW = """        // Helium: the address bar preference owns the only toolbar row.
        return false;
"""
IMPORTS_OLD = """import org.chromium.base.DeviceInfo;
import org.chromium.build.annotations.NullMarked;
"""
IMPORTS_NEW = """import org.chromium.build.annotations.NullMarked;
"""
FORM_FACTOR_IMPORT_OLD = """import org.chromium.components.embedder_support.util.UrlUtilities;
import org.chromium.ui.base.DeviceFormFactor;
"""
FORM_FACTOR_IMPORT_NEW = """import org.chromium.components.embedder_support.util.UrlUtilities;
"""
LEGACY_ELIGIBLE = """        // Helium: offer the bottom toolbar in desktop mode and on car units too.
        return ChromeFeatureList.sAndroidBottomBar.isEnabled();
"""
LEGACY_DISABLED_ELIGIBLE = """        // Helium: expose and allow the bottom toolbar on every old-android form factor.
        // The matching native feature is enabled by the old-android build patch.
        return true;
"""
CONFIG_MARKER = "Helium: the address bar preference owns the only toolbar row."
MOVE_TOOLBAR_MARKER = "Helium: the address bar does not move into Appearance on old-android."
MOVE_TOOLBAR_METHOD_OLD = """    public static boolean shouldMoveToolbarSettingsToAppearance(Context context) {
        return ChromeFeatureList.sAndroidBottomBar.isEnabled()
                && !DeviceInfo.isAutomotive()
                && (DeviceInfo.isFoldable()
                        || !DeviceFormFactor.isNonMultiDisplayContextOnTablet(context))
                && ChromeFeatureList.sAndroidBottomBarMoveToolbarSettingsToAppearance.getValue();
    }
"""
MOVE_TOOLBAR_METHOD_NEW = """    public static boolean shouldMoveToolbarSettingsToAppearance(Context context) {
        // Helium: the address bar does not move into Appearance on old-android.
        return false;
    }
"""
TOGGLE_OLD = """    public static boolean shouldShowSettingsToggle(Context context) {
        return isBottomBarEligible(context)
                && ChromeFeatureList.sAndroidBottomBarShowSettingsToggle.getValue();
    }

"""
TOGGLE_NEW = """    public static boolean shouldShowSettingsToggle(Context context) {
        // Helium: keep the address bar top/bottom setting visible even though the
        // separate bottom bar feature is disabled.
        return true;
    }
"""
TOGGLE_MARKER = "Helium: keep the address bar top/bottom setting visible"
LEGACY_TOGGLE_MARKER = "Helium: keep the bottom toolbar option visible on every old-android device."
ACTIVITY_OBSERVER_OLD = """            if (BottomBarConfigUtils.shouldShowSettingsToggle(this)) {
                new BottomBarEnabledChangeObserver(
                        this,
                        getLifecycleDispatcher(),
                        mBottomBarHostManager != null,
                        this::doRecreateActivity);
            }
"""
ACTIVITY_OBSERVER_V158 = """            // Observe BOTTOM_BAR_ENABLED when the Settings toggle or the education flow (where
            // tapping \"Try it now\" in the opt-in dialog enables the bottom bar) can change it, so
            // the activity recreates to inflate or remove the bottom bar. The observer registers
            // itself with ActivityLifecycleDispatcher and unregisters on destroy.
            if (BottomBarConfigUtils.shouldObserveBottomBarEnabledChanges(this)) {
                new BottomBarEnabledChangeObserver(
                        this,
                        getLifecycleDispatcher(),
                        mBottomBarHostManager != null,
                        this::doRecreateActivity);
            }
"""
ACTIVITY_OBSERVER_NEW = """            // Helium: the separate bottom bar is disabled on old-android; do not observe its preference.
"""
ACTIVITY_OBSERVER_MIGRATED = """            // Helium: the address-bar position is the sole bottom-toolbar setting.
            new BottomBarEnabledChangeObserver(
                    this,
                    getLifecycleDispatcher(),
                    mBottomBarHostManager != null,
                    this::doRecreateActivity);
"""
ACTIVITY_OBSERVER_MARKER = "Helium: the separate bottom bar is disabled on old-android; do not observe its preference."
ACTIVITY_OBSERVER_IMPORT = "import org.chromium.chrome.browser.bottombar.BottomBarEnabledChangeObserver;\n"

def patch_feature_list(src_dir: str) -> bool:
    path = os.path.join(src_dir, FEATURE_LIST)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)

    with open(path, "r", encoding="utf-8") as handle:
        content = handle.read()

    if FEATURE_MARKER in content:
        return False
    if LEGACY_FEATURE_MARKER in content:
        content = content.replace(
            "// Helium: the bottom toolbar must be available on car head units as well.\n"
            "BASE_FEATURE(kAndroidBottomBar, base::FEATURE_ENABLED_BY_DEFAULT);",
            FEATURE_NEW,
            1,
        )
    elif FEATURE_OLD in content:
        content = content.replace(FEATURE_OLD, FEATURE_NEW, 1)
    else:
        raise RuntimeError(f"bottom bar feature definition not found in {path}")

    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)
    print(f"Patched old-android bottom bar feature flag: {path}")
    return True


def patch_java_feature_flag(src_dir: str) -> bool:
    path = os.path.join(src_dir, JAVA_FEATURE_LIST)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)

    with open(path, "r", encoding="utf-8") as handle:
        content = handle.read()

    if JAVA_FLAG_MARKER in content:
        return False
    if content.count(JAVA_FLAG_OLD) == 1:
        content = content.replace(JAVA_FLAG_OLD, JAVA_FLAG_NEW, 1)
    elif content.count(LEGACY_JAVA_FLAG) == 1:
        content = content.replace(
            "    public static final CachedFlag sAndroidBottomBar =\n"
            "            newCachedFlag(ANDROID_BOTTOM_BAR, true, /* defaultValueInTests= */ true);",
            JAVA_FLAG_NEW.rstrip("\n"),
            1,
        )
    else:
        raise RuntimeError(f"bottom bar Java feature flag not found in {path}")

    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)
    print(f"Patched old-android bottom bar Java feature flag: {path}")
    return True


def patch_config_utils(src_dir: str) -> bool:
    path = os.path.join(src_dir, CONFIG_UTILS)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)

    with open(path, "r", encoding="utf-8") as handle:
        content = handle.read()
    original = content

    eligibility_anchors = (
        ELIGIBLE_OLD,
        LEGACY_ELIGIBLE,
        LEGACY_DISABLED_ELIGIBLE,
        "        // Helium: expose and allow the bottom toolbar on every old-android form factor.\n"
        "        // The matching native feature is enabled by the old-android build patch.\n"
        "        return true;\n",
    )
    if CONFIG_MARKER not in content:
        for anchor in eligibility_anchors:
            if anchor in content:
                content = content.replace(anchor, ELIGIBLE_NEW, 1)
                break
        else:
            raise RuntimeError(f"bottom bar eligibility anchor not found in {path}")

    if MOVE_TOOLBAR_MARKER not in content and MOVE_TOOLBAR_METHOD_OLD in content:
        content = content.replace(MOVE_TOOLBAR_METHOD_OLD, MOVE_TOOLBAR_METHOD_NEW, 1)

    if IMPORTS_OLD in content:
        content = content.replace(IMPORTS_OLD, IMPORTS_NEW, 1)
    if FORM_FACTOR_IMPORT_OLD in content:
        content = content.replace(FORM_FACTOR_IMPORT_OLD, FORM_FACTOR_IMPORT_NEW, 1)

    if TOGGLE_OLD in content:
        content = content.replace(TOGGLE_OLD, TOGGLE_NEW, 1)
    elif LEGACY_TOGGLE_MARKER in content:
        legacy_toggle = (
            "        // Helium: keep the bottom toolbar option visible on every old-android device.\n"
            "        return true;"
        )
        if legacy_toggle not in content:
            raise RuntimeError(f"legacy bottom bar setting toggle anchor not found in {path}")
        content = content.replace(legacy_toggle, TOGGLE_NEW.split("{\n", 1)[1].rsplit("\n}", 1)[0], 1)
    elif TOGGLE_MARKER not in content:
        toggle_match = re.search(
            r"(?ms)^    public static boolean shouldShowSettingsToggle\(Context context\) \{.*?^    \}",
            content,
        )
        if toggle_match:
            content = content[:toggle_match.start()] + TOGGLE_NEW.rstrip() + "\n" + content[toggle_match.end():]
        else:
            raise RuntimeError(f"bottom bar setting toggle anchor not found in {path}")

    if content != original:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(content)
        print(f"Patched old-android bottom bar eligibility: {path}")
        return True
    return False


def patch_default_user_enabled(src_dir: str) -> bool:
    path = os.path.join(src_dir, DEFAULT_USER_ENABLED_PATH)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)

    with open(path, "r", encoding="utf-8") as handle:
        content = handle.read()

    if DEFAULT_USER_ENABLED_MARKER in content:
        return False
    if content.count(DEFAULT_USER_ENABLED_OLD) != 1:
        raise RuntimeError(f"bottom bar default user setting not found in {path}")

    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content.replace(DEFAULT_USER_ENABLED_OLD, DEFAULT_USER_ENABLED_NEW, 1))
    print(f"Set old-android bottom bar default to disabled: {path}")
    return True


def patch_activity_observer(src_dir: str) -> bool:
    path = os.path.join(src_dir, CHROME_TABBED_ACTIVITY)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)

    with open(path, "r", encoding="utf-8") as handle:
        content = handle.read()

    if ACTIVITY_OBSERVER_MARKER in content:
        updated = content.replace(ACTIVITY_OBSERVER_IMPORT, "", 1)
        if updated == content:
            return False
        content = updated
    else:
        if ACTIVITY_OBSERVER_OLD in content:
            content = content.replace(ACTIVITY_OBSERVER_OLD, ACTIVITY_OBSERVER_NEW, 1)
        elif ACTIVITY_OBSERVER_V158 in content:
            content = content.replace(ACTIVITY_OBSERVER_V158, ACTIVITY_OBSERVER_NEW, 1)
        elif ACTIVITY_OBSERVER_MIGRATED in content:
            content = content.replace(ACTIVITY_OBSERVER_MIGRATED, ACTIVITY_OBSERVER_NEW, 1)
        else:
            raise RuntimeError(f"bottom bar observer anchor not found in {path}")
        content = content.replace(ACTIVITY_OBSERVER_IMPORT, "", 1)

    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)
    print(f"Disabled bottom bar preference observer on old-android: {path}")
    return True


def patch_toolbar_position_controller(src_dir: str) -> bool:
    path = os.path.join(src_dir, TOOLBAR_POSITION_CONTROLLER)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    with open(path, encoding="utf-8") as handle:
        content = handle.read()
    changed = False
    if BOTTOM_LAYER_HEIGHT_MARKER not in content and BOTTOM_LAYER_HEIGHT_OLD in content:
        content = content.replace(BOTTOM_LAYER_HEIGHT_OLD, BOTTOM_LAYER_HEIGHT_NEW, 1)
        changed = True
    if POSITION_LAYOUT_MARKER not in content and POSITION_LAYOUT_OLD in content:
        content = content.replace(POSITION_LAYOUT_OLD, POSITION_LAYOUT_NEW, 1)
        changed = True
    elif POSITION_LAYOUT_MARKER in content and "browserControlsHeightMatches" not in content:
        stale_height_check = """        if (newControlsPosition == mCurrentPosition.get()
                && layoutMatchesPosition
                && browserControlsPositionMatches) return;
"""
        replacement_height_check = """        boolean browserControlsHeightMatches =
                mBrowserControlsSizer.getBottomControlsHeight()
                        == mBottomControlsStacker.getTotalHeight();
        if (newControlsPosition == mCurrentPosition.get()
                && layoutMatchesPosition
                && browserControlsPositionMatches
                && browserControlsHeightMatches) return;
"""
        if stale_height_check not in content:
            raise RuntimeError(f"stale toolbar position early-return anchor not found in {path}")
        content = content.replace(stale_height_check, replacement_height_check, 1)
        changed = True
    if POSITION_CAPTURE_MARKER not in content:
        if POSITION_CAPTURE_OLD not in content or POSITION_CAPTURE_INSERT_OLD not in content:
            raise RuntimeError(f"toolbar bottom capture anchors not found in {path}")
        content = content.replace(POSITION_CAPTURE_OLD, POSITION_CAPTURE_NEW, 1)
        content = content.replace(POSITION_CAPTURE_INSERT_OLD, POSITION_CAPTURE_INSERT_NEW, 1)
        changed = True
    if POSITION_REQUEST_LAYOUT_OLD in content:
        content = content.replace(POSITION_REQUEST_LAYOUT_OLD, POSITION_REQUEST_LAYOUT_NEW, 1)
        changed = True
    duplicate_top_margin = """        layoutParams.topMargin =
                newControlsPosition == ControlsPosition.TOP ? heightAboveToolbar : 0;"""
    fixed_top_margin = """        // Old-android renders the tab strip as a separate layer; do not add its height again.
        layoutParams.topMargin = 0;"""
    if duplicate_top_margin in content:
        content = content.replace(duplicate_top_margin, fixed_top_margin, 1)
        changed = True
    if POSITION_DIAGNOSTIC_MARKER not in content:
        if POSITION_DIAGNOSTIC_OLD not in content:
            raise RuntimeError(f"toolbar position diagnostic anchor not found in {path}")
        content = content.replace(POSITION_DIAGNOSTIC_OLD, POSITION_DIAGNOSTIC_NEW, 1)
        if POSITION_DIAGNOSTIC_AFTER_OLD in content:
            content = content.replace(POSITION_DIAGNOSTIC_AFTER_OLD, POSITION_DIAGNOSTIC_AFTER_NEW, 1)
        changed = True
    elif "old-android position target=%s" in content:
        start = content.find("        // Helium: diagnose old-android toolbar position layout.")
        end = content.find("        if (animatingToTop || animatingToBottom)", start)
        if start >= 0 and end >= 0:
            replacement = POSITION_DIAGNOSTIC_NEW.rstrip() + "\n"
            content = content[:start] + replacement + content[end:]
            changed = True
    # Normalize M159 declaration placement after all legacy anchor rewrites.
    # Several patch generations insert these declarations at different points;
    # the variables must be declared before the first top-height calculation.
    declaration_block = (
        "        int controlContainerHeight = mControlContainer.getToolbarHeight();\n"
        "        int newTopHeight;\n"
    )
    content = content.replace("        int controlContainerHeight = mControlContainer.getToolbarHeight();\n", "")
    content = content.replace("        int newTopHeight;\n", "")
    height_anchor = "        int oldAndroidTabStripHeight ="
    if height_anchor not in content:
        raise RuntimeError(f"toolbar height declaration anchor not found in {path}")
    content = content.replace(height_anchor, declaration_block + height_anchor, 1)
    changed = True

    if not changed:
        if (
            POSITION_LAYOUT_MARKER in content
            and POSITION_CAPTURE_MARKER in content
            and POSITION_REQUEST_LAYOUT_NEW in content
            and POSITION_DIAGNOSTIC_MARKER in content
        ):
            return False
        raise RuntimeError(f"toolbar position layout anchor not found in {path}")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)
    return True


def ensure_toolbar_layout_file_logger(src_dir: str) -> bool:
    logger_path = os.path.join(
        src_dir,
        "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/ToolbarLayoutFileLogger.java",
    )
    logger_source = """package org.chromium.chrome.browser.toolbar;

import android.content.Context;
import org.chromium.base.ContextUtils;
import java.io.File;
import java.io.FileWriter;
import java.util.Date;

/** Writes old-android toolbar layout diagnostics outside logcat. */
public final class ToolbarLayoutFileLogger {
    // Set true only while collecting a targeted layout trace.
    private static final boolean ENABLE_FILE_LOGGING = true;
    private static File sLogFile;
    private ToolbarLayoutFileLogger() {}
    public static synchronized void append(String message) {
        if (!ENABLE_FILE_LOGGING) return;
        try {
            Context context = ContextUtils.getApplicationContext();
            File externalRoot = context.getExternalFilesDir(null);
            File directory = externalRoot == null
                    ? new File(context.getFilesDir(), "old-android-debug")
                    : new File(externalRoot, "old-android-debug");
            if (!directory.isDirectory() && !directory.mkdirs()) {
                directory = new File(context.getFilesDir(), "old-android-debug");
                if (!directory.isDirectory() && !directory.mkdirs()) return;
            }
            if (sLogFile == null) sLogFile = new File(directory, "toolbar-layout.log");
            FileWriter writer = new FileWriter(sLogFile, true);
            writer.write(new Date() + " " + message + "\\n");
            writer.close();
        } catch (Throwable ignored) {
            // Diagnostics must never affect browser behavior.
        }
    }
}
"""
    changed = False
    logger_matches = False
    if os.path.isfile(logger_path):
        with open(logger_path, encoding="utf-8") as handle:
            logger_matches = handle.read() == logger_source
    if not logger_matches:
        os.makedirs(os.path.dirname(logger_path), exist_ok=True)
        Path(logger_path).write_text(logger_source, encoding="utf-8")
        changed = True
    build_path = os.path.join(src_dir, "chrome/browser/ui/android/toolbar/BUILD.gn")
    if not os.path.isfile(build_path):
        return changed
    build_text = Path(build_path).read_text(encoding="utf-8")
    source_line = '    "java/src/org/chromium/chrome/browser/toolbar/ToolbarLayoutFileLogger.java",\n'
    anchor_line = '    "java/src/org/chromium/chrome/browser/toolbar/ToolbarLongPressMenuHandler.java",\n'
    if source_line not in build_text:
        if anchor_line not in build_text:
            raise SystemExit(f"Toolbar core BUILD anchor missing: {build_path}")
        Path(build_path).write_text(build_text.replace(anchor_line, anchor_line + source_line, 1), encoding="utf-8")
        changed = True
    return changed

def patch_bottom_controls_browser_height(src_dir: str) -> bool:
    path = os.path.join(src_dir, "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/bottom/BottomControlsMediator.java")
    text = open(path, encoding="utf-8").read()
    if '"bottom mediator height="' in text:
        return False
    old = """        mBottomControlsHeight = height;
        mModel.set(BottomControlsProperties.ANDROID_VIEW_HEIGHT_NO_PADDING, height);
        mBottomControlsStacker.requestLayerUpdate(false);"""
    new = """        mBottomControlsHeight = height;
        mModel.set(BottomControlsProperties.ANDROID_VIEW_HEIGHT_NO_PADDING, height);
        mBottomControlsStacker.requestLayerUpdate(false);
        org.chromium.chrome.browser.toolbar.ToolbarLayoutFileLogger.append(
                "bottom mediator height=" + height
                        + " layerHeight=" + getHeight()
                        + " layerVisibility=" + getLayerVisibility()
                        + " stackerTotal=" + mBottomControlsStacker.getTotalHeight()
                        + " stackerMin=" + mBottomControlsStacker.getTotalMinHeight()
                        + " browserBottom=" + getBrowserControls().getBottomControlsHeight()
                        + " controlsPosition=" + getBrowserControls().getControlsPosition());"""
    if old not in text: raise RuntimeError(f"bottom controls height anchor missing: {path}")
    open(path, "w", encoding="utf-8").write(text.replace(old, new, 1))
    return True

def patch_source_tree(src_dir: str) -> bool:
    logger_changed = ensure_toolbar_layout_file_logger(src_dir)
    bottom_height_changed = patch_bottom_controls_browser_height(src_dir)
    feature_changed = patch_feature_list(src_dir)
    position_changed = patch_toolbar_position_controller(src_dir)
    java_flag_changed = patch_java_feature_flag(src_dir)
    config_changed = patch_config_utils(src_dir)
    default_changed = patch_default_user_enabled(src_dir)
    observer_changed = patch_activity_observer(src_dir)
    toolbar_manager_path = os.path.join(src_dir, TOOLBAR_MANAGER)
    with open(toolbar_manager_path, "r", encoding="utf-8") as handle:
        toolbar_manager_content = handle.read()
    viewport_inset_changed = False
    field_anchor = (
        "    private final SettableNonNullObservableSupplier<Integer> mBottomToolbarControlsOffsetSupplier =\n"
        "            ObservableSuppliers.createNonNull(0);\n"
    )
    old_inset_field = """    // Helium: reserve bottom toolbar space for web contents.
    private final SettableMonotonicObservableSupplier<Integer>
            mBottomToolbarApplicationInsetSupplier = ObservableSuppliers.createMonotonic();
"""
    if old_inset_field in toolbar_manager_content:
        toolbar_manager_content = toolbar_manager_content.replace(
            old_inset_field, APPLICATION_VIEWPORT_INSET_FIELD, 1
        )
        viewport_inset_changed = True
    if viewport_inset_changed or field_anchor in toolbar_manager_content:
        if TOOLBAR_MANAGER_CONTEXT_IMPORT not in toolbar_manager_content:
            first_import = toolbar_manager_content.find("import ")
            if first_import < 0:
                raise RuntimeError(f"ToolbarManager import anchor not found in {toolbar_manager_path}")
            toolbar_manager_content = (
                toolbar_manager_content[:first_import]
                + TOOLBAR_MANAGER_CONTEXT_IMPORT
                + toolbar_manager_content[first_import:]
            )
            viewport_inset_changed = True
    old_inset_method = """    private void updateBottomToolbarApplicationInset() {
        boolean hideTabStrip =
                ContextUtils.getAppSharedPreferences().getBoolean("hide_desktop_tab_strip", false);
        int inset =
                mBrowserControlsSizer.getControlsPosition() == ControlsPosition.BOTTOM
                                && !hideTabStrip
                        ? mBrowserControlsSizer.getBottomControlsHeight()
                        : 0;
        mBottomToolbarApplicationInsetSupplier.set(inset);
    }

"""
    previous_inset_method = """    private void updateBottomToolbarApplicationInset() {
        int inset =
                mBrowserControlsSizer.getControlsPosition() == ControlsPosition.BOTTOM
                        ? mBrowserControlsSizer.getBottomControlsHeight()
                        : 0;
        mBottomToolbarApplicationInsetSupplier.set(inset);
    }

"""
    if old_inset_method in toolbar_manager_content or previous_inset_method in toolbar_manager_content:
        toolbar_manager_content = toolbar_manager_content.replace(
            old_inset_method if old_inset_method in toolbar_manager_content else previous_inset_method,
            APPLICATION_VIEWPORT_INSET_METHOD,
            1,
        )
        viewport_inset_changed = True
    if APPLICATION_VIEWPORT_INSET_MARKER not in toolbar_manager_content and field_anchor in toolbar_manager_content:
        toolbar_manager_content = toolbar_manager_content.replace(
            field_anchor, field_anchor + APPLICATION_VIEWPORT_INSET_FIELD, 1
        )

        if APPLICATION_VIEWPORT_INSET_INIT_ANCHOR not in toolbar_manager_content:
            raise RuntimeError(f"bottom toolbar viewport inset init anchor not found in {toolbar_manager_path}")
        toolbar_manager_content = toolbar_manager_content.replace(
            APPLICATION_VIEWPORT_INSET_INIT_ANCHOR,
            APPLICATION_VIEWPORT_INSET_INIT_ANCHOR + APPLICATION_VIEWPORT_INSET_INIT,
            1,
        )

        observer_tail = """                    }
                };
        mBrowserControlsSizer.addObserver(mBrowserControlsObserver);
"""
        observer_replacement = """                    }

                    @Override
                    public void onBottomControlsHeightChanged(
                            int bottomControlsHeight, int bottomControlsMinHeight) {
                        updateBottomToolbarApplicationInset();
                    }

                    @Override
                    public void onControlsPositionChanged(@ControlsPosition int controlsPosition) {
                        updateBottomToolbarApplicationInset();
                    }
                };
        mBrowserControlsSizer.addObserver(mBrowserControlsObserver);
"""
        if observer_tail not in toolbar_manager_content:
            raise RuntimeError(f"bottom toolbar viewport inset observer anchor not found in {toolbar_manager_path}")
        toolbar_manager_content = toolbar_manager_content.replace(
            observer_tail, observer_replacement, 1
        )

        method_anchor = "    /** Enable the bottom controls. */\n"
        if method_anchor not in toolbar_manager_content:
            raise RuntimeError(f"bottom toolbar viewport inset method anchor not found in {toolbar_manager_path}")
        toolbar_manager_content = toolbar_manager_content.replace(
            method_anchor, APPLICATION_VIEWPORT_INSET_METHOD + method_anchor, 1
        )
        viewport_inset_changed = True

    controls_changed = False
    if ENABLE_BOTTOM_CONTROLS_MARKER not in toolbar_manager_content:
        method_start = toolbar_manager_content.find(ENABLE_BOTTOM_CONTROLS_START)
        method_end = toolbar_manager_content.find(ENABLE_BOTTOM_CONTROLS_END, method_start)
        if method_start < 0 or method_end < 0:
            raise RuntimeError(f"bottom controls enable method not found in {toolbar_manager_path}")
        toolbar_manager_content = (
            toolbar_manager_content[:method_start]
            + ENABLE_BOTTOM_CONTROLS_REPLACEMENT
            + toolbar_manager_content[method_end:]
        )
        controls_changed = True
    elif ENABLE_BOTTOM_CONTROLS_PREVIOUS in toolbar_manager_content:
        toolbar_manager_content = toolbar_manager_content.replace(
            ENABLE_BOTTOM_CONTROLS_PREVIOUS, ENABLE_BOTTOM_CONTROLS_REPLACEMENT, 1
        )
        controls_changed = True
    elif ENABLE_BOTTOM_CONTROLS_OLD in toolbar_manager_content:
        toolbar_manager_content = toolbar_manager_content.replace(
            ENABLE_BOTTOM_CONTROLS_OLD, ENABLE_BOTTOM_CONTROLS_REPLACEMENT, 1
        )
        controls_changed = True
    elif "enableBottomBar();" in toolbar_manager_content:
        method_start = toolbar_manager_content.find(ENABLE_BOTTOM_CONTROLS_START)
        method_end = toolbar_manager_content.find(ENABLE_BOTTOM_CONTROLS_END, method_start)
        if method_start < 0 or method_end < 0:
            raise RuntimeError(f"bottom controls enable method not found in {toolbar_manager_path}")
        toolbar_manager_content = (
            toolbar_manager_content[:method_start]
            + ENABLE_BOTTOM_CONTROLS_REPLACEMENT
            + toolbar_manager_content[method_end:]
        )
        controls_changed = True
    elif "enableBottomBar();" in toolbar_manager_content:
        method_start = toolbar_manager_content.find(ENABLE_BOTTOM_CONTROLS_START)
        method_end = toolbar_manager_content.find(ENABLE_BOTTOM_CONTROLS_END, method_start)
        if method_start < 0 or method_end < 0:
            raise RuntimeError(f"legacy bottom controls enable method not found in {toolbar_manager_path}")
        toolbar_manager_content = (
            toolbar_manager_content[:method_start]
            + LEGACY_ENABLE_BOTTOM_CONTROLS_REPLACEMENT
            + toolbar_manager_content[method_end:]
        )
        controls_changed = True
    if controls_changed or viewport_inset_changed:
        with open(toolbar_manager_path, "w", encoding="utf-8") as handle:
            handle.write(toolbar_manager_content)

    activity_path = os.path.join(src_dir, CHROME_TABBED_ACTIVITY)
    with open(activity_path, "r", encoding="utf-8") as handle:
        activity_content = handle.read()
    host_changed = False
    if BOTTOM_BAR_HOST_LEGACY_LOG in activity_content:
        activity_content = activity_content.replace(
            BOTTOM_BAR_HOST_LEGACY_LOG,
            BOTTOM_BAR_HOST_METHOD_NEW.split("\n", 1)[1].split(
                "        // Helium: old-android uses", 1
            )[0].rstrip(),
            1,
        )
        with open(activity_path, "w", encoding="utf-8") as handle:
            handle.write(activity_content)
        host_changed = True
    elif BOTTOM_BAR_HOST_METHOD_MARKER not in activity_content:
        if BOTTOM_BAR_HOST_METHOD_OLD not in activity_content:
            raise RuntimeError(f"bottom bar host method anchor not found in {activity_path}")
        activity_content = activity_content.replace(
            BOTTOM_BAR_HOST_METHOD_OLD, BOTTOM_BAR_HOST_METHOD_NEW, 1
        )
        with open(activity_path, "w", encoding="utf-8") as handle:
            handle.write(activity_content)
        host_changed = True
        print(f"Disabled old-android BottomBarHostManager creation: {activity_path}")
    return (
        feature_changed
        or position_changed
        or java_flag_changed
        or config_changed
        or default_changed
        or observer_changed
        or host_changed
        or controls_changed
        or viewport_inset_changed
    )


if __name__ == "__main__":
    try:
        patch_source_tree(sys.argv[1] if len(sys.argv) > 1 else ".")
    except (FileNotFoundError, RuntimeError) as error:
        print(f"[patch_old_android_bottom_toolbar] {error}", file=sys.stderr)
        raise SystemExit(1)
