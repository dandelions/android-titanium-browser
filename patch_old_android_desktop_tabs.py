#!/usr/bin/env python3
"""Expose address-bar settings and optional tab-strip hiding on old-android."""

from pathlib import Path
import re
import sys


MAIN_SETTINGS = Path("chrome/android/java/src/org/chromium/chrome/browser/settings/MainSettings.java")
ADDRESS_BAR_FRAGMENT = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/settings/"
    "AddressBarSettingsFragment.java"
)
ADDRESS_BAR_XML = Path("chrome/browser/ui/android/toolbar/java/res/xml/address_bar_settings.xml")
ADDRESS_BAR_PREFERENCE = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/settings/"
    "AddressBarPreference.java"
)
TOOLBAR_MANAGER = Path("chrome/android/java/src/org/chromium/chrome/browser/toolbar/ToolbarManager.java")
BOTTOM_APP_BAR_HEIGHT_MARKER = "Helium: old-android bottom app bar is always the one-row address bar."
BOTTOM_APP_BAR_HEIGHT_LEGACY_MARKER = "Helium: old-android bottom app bar uses one-row toolbar height."
BOTTOM_APP_BAR_HEIGHT_LEGACY = """                        // Helium: old-android bottom app bar uses one-row toolbar height.
                        mToolbarPositionSupplier.get() == ControlsPosition.BOTTOM
                                ? mControlContainer.getToolbarHeight()
                                : BottomBarUtils.getBottomBarHeight(
                                        mActivity,
                                        mToolbarPositionSupplier.get() == ControlsPosition.BOTTOM),
"""
BOTTOM_APP_BAR_HEIGHT_OLD = """                        BottomBarUtils.getBottomBarHeight(
                                mActivity,
                                mToolbarPositionSupplier.get() == ControlsPosition.BOTTOM),
"""
BOTTOM_APP_BAR_HEIGHT_NEW = """                        // Helium: old-android bottom app bar is always the one-row address bar.
                        mControlContainer.getToolbarHeight(),
"""
LAYOUT_MANAGER = Path(
    "chrome/android/java/src/org/chromium/chrome/browser/compositor/layouts/LayoutManagerImpl.java"
)
BOTTOM_SCENE_LAYER = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/bottom/"
    "ScrollingBottomViewSceneLayer.java"
)
BOTTOM_CONTROLS_MEDIATOR = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/bottom/"
    "BottomControlsMediator.java"
)
BOTTOM_CONTROLS_BINDER = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/bottom/"
    "BottomControlsViewBinder.java"
)
BOTTOM_CONTROLS_COORDINATOR = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/bottom/"
    "BottomControlsCoordinator.java"
)
MINI_ORIGIN_BAR = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/"
    "MiniOriginBarController.java"
)
STRINGS = Path("chrome/browser/ui/android/strings/android_chrome_strings.grd")

MAIN_OLD = """        return !DeviceInfo.isAutomotive()
                && (DeviceInfo.isFoldable()
                        || !DeviceFormFactor.isNonMultiDisplayContextOnTablet(context));"""
MAIN_V158_OLD = """        return !BottomBarConfigUtils.shouldMoveToolbarSettingsToAppearance(context)
                && !DeviceInfo.isAutomotive()
                && (DeviceInfo.isFoldable()
                        || !DeviceFormFactor.isNonMultiDisplayContextOnTablet(context));"""
MAIN_NEW = """        // Helium: address bar position remains configurable in desktop and automotive modes.
        return true;"""
MAIN_MARKER = "Helium: address bar position remains configurable in desktop and automotive modes."

FRAGMENT_IMPORT_OLD = "import androidx.annotation.VisibleForTesting;\n\nimport org.chromium.base.DeviceInfo;\n"
FRAGMENT_IMPORT_NEW = """import androidx.annotation.VisibleForTesting;

import androidx.preference.Preference;

import org.chromium.base.ContextUtils;
import org.chromium.base.DeviceInfo;
"""
FRAGMENT_METHOD_OLD = """        overrideDescriptionIfFoldable();
    }

    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
        overrideDescriptionIfFoldable();
"""
FRAGMENT_METHOD_NEW = """        overrideDescriptionIfFoldable();
        updateHideDesktopTabsPreference();
    }

    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
        overrideDescriptionIfFoldable();
        updateHideDesktopTabsPreference();
"""
FRAGMENT_UPDATE_ANCHOR = """    private void overrideDescriptionIfFoldable() {
"""
FRAGMENT_UPDATE_METHOD_STORAGE_OLD = """    private void updateHideDesktopTabsPreference() {
        Preference preference = findPreference("hide_desktop_tab_strip");
        if (preference != null) {
            preference.setVisible(
                    DeviceFormFactor.getUiMode() == DeviceFormFactor.UI_MODE_DESKTOP
                            || DeviceFormFactor.isNonMultiDisplayContextOnTablet(getContext()));
        }
    }

"""
FRAGMENT_UPDATE_METHOD = """    private void updateHideDesktopTabsPreference() {
        Preference preference = findPreference("hide_desktop_tab_strip");
        if (preference != null) {
            preference.setVisible(
                    DeviceFormFactor.getUiMode() == DeviceFormFactor.UI_MODE_DESKTOP
                            || DeviceFormFactor.isNonMultiDisplayContextOnTablet(getContext()));
            boolean hideTabStrip =
                    ContextUtils.getAppSharedPreferences()
                            .getBoolean("hide_desktop_tab_strip", false);
            preference.setPersistent(false);
            preference.setOnPreferenceChangeListener(
                    (changedPreference, newValue) -> {
                        boolean shouldHide = (Boolean) newValue;
                        return ContextUtils.getAppSharedPreferences()
                                .edit()
                                .putBoolean("hide_desktop_tab_strip", shouldHide)
                                .commit();
                    });
            ((androidx.preference.TwoStatePreference) preference).setChecked(hideTabStrip);
        }
    }

"""
FRAGMENT_UPDATE_METHOD_LEGACY = """    private void updateHideDesktopTabsPreference() {
        Preference preference = findPreference("hide_desktop_tab_strip");
        if (preference != null) {
            preference.setVisible(DeviceFormFactor.getUiMode() == DeviceFormFactor.UI_MODE_DESKTOP);
        }
    }

"""
FRAGMENT_MARKER = "private void updateHideDesktopTabsPreference()"

ADDRESS_BAR_SET_OLD = """        sharedPreferencesManager.writeInt(ChromePreferenceKeys.TOOLBAR_TOP_ANCHORED, sharedPref);
"""
ADDRESS_BAR_SET_NEW = """        sharedPreferencesManager.writeInt(ChromePreferenceKeys.TOOLBAR_TOP_ANCHORED, sharedPref);
        // Helium: synchronize the legacy toolbar preference with Chromium's local source of truth.
        if (localPrefService != null) {
            localPrefService.setBoolean(
                    Pref.IS_OMNIBOX_IN_BOTTOM_POSITION, isToolbarAtBottom(sharedPref));
        }
"""
ADDRESS_BAR_SET_MARKER = "Helium: synchronize the legacy toolbar preference with Chromium's local source of truth."
ADDRESS_BAR_SET_LEGACY_MARKER = "Helium: the address-bar choice also controls whether bottom controls are inflated."
ADDRESS_BAR_SET_LEGACY = """        sharedPreferencesManager.writeInt(ChromePreferenceKeys.TOOLBAR_TOP_ANCHORED, sharedPref);
        // Helium: the address-bar choice also controls whether bottom controls are inflated.
        ChromeSharedPreferences.getInstance()
                .writeBoolean(
                        ChromePreferenceKeys.BOTTOM_BAR_ENABLED,
                        isToolbarAtBottom(sharedPref));
"""

XML_ANCHOR = """    <org.chromium.chrome.browser.toolbar.settings.AddressBarPreference
        android:key="address_bar_preference"
        android:selectable="false"
        app:allowDividerAbove="false"
        app:allowDividerBelow="false" />
"""
XML_NEW = XML_ANCHOR + """
    <org.chromium.components.browser_ui.settings.ChromeSwitchPreference
        android:key="hide_desktop_tab_strip"
        android:title="@string/hide_desktop_tab_strip_title" />
"""
XML_MARKER = 'android:key="hide_desktop_tab_strip"'

MANAGER_IMPORT_OLD = "import android.content.SharedPreferences;\n"
MANAGER_IMPORT_NEW = """import android.content.SharedPreferences;
import android.content.SharedPreferences.OnSharedPreferenceChangeListener;

import org.chromium.base.Log;
"""
MANAGER_CLASS_OLD = """                FuseboxControls {
"""
MANAGER_CLASS_NEW = """                FuseboxControls,
                OnSharedPreferenceChangeListener {
"""
MANAGER_PREF_KEY = "hide_desktop_tab_strip"
MANAGER_INITIAL_HEIGHT_OLD = """        int initialTabStripHeight =
                suppressTabStripAtStart ? 0 : mToolbarLayout.getTabStripHeightFromResource();
"""
MANAGER_INITIAL_HEIGHT_NEW = f"""        int initialTabStripHeight =
                shouldHideDesktopTabStrip()
                        ? 0
                        : mToolbarLayout.getTabStripHeightFromResource();
"""
MANAGER_SUPPRESS_COORDINATOR_OLD = """                        snackbarManager,
                        suppressTabStripAtStart);
"""
MANAGER_SUPPRESS_COORDINATOR_NEW = """                        snackbarManager,
                        shouldHideDesktopTabStrip());
"""
MANAGER_INIT_ANCHOR = """        mActivity = activity;
        mWindowAndroid = windowAndroid;
"""
MANAGER_INIT_NEW = f"""        mActivity = activity;
        ContextUtils.getAppSharedPreferences().registerOnSharedPreferenceChangeListener(this);
        mWindowAndroid = windowAndroid;
"""
MANAGER_NATIVE_ANCHOR = """        if (!BrowserControlsUtils.isForceTopChromeHeightAdjustmentOnStartupEnabled(mActivity)) {
            mTabStripTopControlLayer.set(mToolbar.getTabStripHeight());
        }
"""
MANAGER_NATIVE_NEW = """        if (!BrowserControlsUtils.isForceTopChromeHeightAdjustmentOnStartupEnabled(mActivity)) {
            mTabStripTopControlLayer.set(
                    shouldHideDesktopTabStrip() ? 0 : mToolbar.getTabStripHeight());
        }
"""
MANAGER_DESTROY_ANCHOR = """        mTabStripTopControlLayer.destroy();
"""
MANAGER_DESTROY_NEW = """        ContextUtils.getAppSharedPreferences().unregisterOnSharedPreferenceChangeListener(this);
        mTabStripTopControlLayer.destroy();
"""
MANAGER_POSITION_OBSERVER_OLD = """                    public void onControlsPositionChanged(@ControlsPosition int controlsPosition) {
                        Tab currentTab = mActivityTabProvider.get();
                        applyIncognitoNtpAccessibilityOrder(currentTab);
                    }
"""
MANAGER_POSITION_OBSERVER_NEW = """                    public void onControlsPositionChanged(@ControlsPosition int controlsPosition) {
                        Tab currentTab = mActivityTabProvider.get();
                        applyIncognitoNtpAccessibilityOrder(currentTab);
                        updateToolbarSceneLayerSuppression();
                        Log.i(
                                "HeliumTabLayout",
                                "position changed=%s topControls=%d bottomControls=%d",
                                controlsPosition == ControlsPosition.BOTTOM ? "BOTTOM" : "TOP",
                                mBrowserControlsSizer.getTopControlsHeight(),
                                mBrowserControlsSizer.getBottomControlsHeight());
                        if (mStripLayoutHelperManager != null) {
                            mStripLayoutHelperManager.onOldAndroidControlsPositionChanged(controlsPosition);
                        }
                        syncOldAndroidTabStripState(controlsPosition);
                    }
"""
MANAGER_NATIVE_INIT_MARKER = "syncOldAndroidTabStripState();"
MANAGER_NATIVE_INIT_OLD = """            mTabStripTopControlLayer.initializeWithNative(stripLayoutHelperManager);
"""
MANAGER_NATIVE_INIT_NEW = """            mTabStripTopControlLayer.initializeWithNative(stripLayoutHelperManager);
            syncOldAndroidTabStripState(null);
"""
MANAGER_POSITION_MARKER = "syncOldAndroidTabStripState();"
MANAGER_POSITION_REFRESH_CALL = """                        if (mStripLayoutHelperManager != null) {
                            mStripLayoutHelperManager.onOldAndroidControlsPositionChanged(controlsPosition);
                        }
"""
MANAGER_LAYOUT_DIAGNOSTIC_MARKER = "Helium: diagnose old-android tab strip layout state."
MANAGER_INSET_REFRESH_MARKER = "Helium: restore the web content viewport when the tab strip is hidden."
MANAGER_LAYOUT_DIAGNOSTIC = """Log.i(
                "HeliumTabLayout",
                "Helium: diagnose old-android tab strip layout state. hide="
                        + hideTabStrip
                        + " bottom="
                        + toolbarAtBottom
                        + " suppress="
                        + suppressTabStrip
                        + " target="
                        + targetHeight
                        + " toolbarHeight="
                        + mToolbar.getHeight()
                        + " topControls="
                        + mBrowserControlsSizer.getTopControlsHeight()
                        + " bottomControls="
                        + mBrowserControlsSizer.getBottomControlsHeight()
                        + " container="
                        + mControlContainer.getView().getLeft()
                        + ","
                        + mControlContainer.getView().getTop()
                        + ".."
                        + mControlContainer.getView().getRight()
                        + ","
                        + mControlContainer.getView().getBottom()
                        + " visibility="
                        + mControlContainer.getView().getVisibility());
"""
TAB_STRIP_COORDINATOR = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/top/tab_strip/"
    "TabStripTransitionCoordinator.java"
)
TAB_STRIP_HEIGHT_PATH = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/top/tab_strip/"
    "HeightTransitionHandler.java"
)
TAB_STRIP_FORCE_MARKER = "Helium: force old-android tab strip visibility refresh."
TAB_STRIP_FORCE_OLD = """    public void suppressTabStrip(boolean suppress) {
        mHeightTransitionHandler.suppressTabStrip(suppress);
"""
TAB_STRIP_FORCE_NEW = """    // Helium: force old-android tab strip visibility refresh.
    public void forceOldAndroidVisibilityRefresh() {
        mHeightTransitionHandler.forceVisibilityRefresh();
        Log.i("TabStripLayer", "old-android force visibility refresh");
        onLayoutWidthChanged(controlContainerView().getWidth(), Callsite.LAYOUT_CHANGE);
    }

    public void suppressTabStrip(boolean suppress) {
        mHeightTransitionHandler.suppressTabStrip(suppress);
"""
TAB_STRIP_HEIGHT_FORCE_MARKER = "Helium: force old-android height transition refresh."
TAB_STRIP_SIZE_GUARD_MARKER = "Helium: allow forced old-android tab strip refresh at unchanged width."
TAB_STRIP_SIZE_GUARD_OLD = """        if (width == mTabStripWidth && topPadding == mTopPadding) return;
"""
TAB_STRIP_SIZE_GUARD_NEW = """        // Helium: allow forced old-android tab strip refresh at unchanged width.
        if (width == mTabStripWidth && topPadding == mTopPadding && !mForceUpdateHeight) return;
"""
TAB_STRIP_HEIGHT_FORCE_OLD = """    void suppressTabStrip(boolean suppress) {
        if (mTabStripSuppressed == suppress) return;

        mTabStripSuppressed = suppress;
        requestTransition(/* isVerticalTabToggle= */ true);
    }
"""
TAB_STRIP_HEIGHT_FORCE_NEW = """    // Helium: force old-android height transition refresh.
    void forceVisibilityRefresh() {
        mForceUpdateHeight = true;
        Log.i(
                "HeliumTabLayout",
                "Helium: tab strip refresh suppressed=" + mTabStripSuppressed
                        + " height=" + mTabStripHeight
                        + " resourceHeight=" + mTabStripHeightFromResource);
        if (mTabStripTransitionDelegateSupplier.get() != null) {
            maybeUpdateTabStripVisibility(/* isVerticalTabToggle= */ true);
        } else {
            requestTransition(/* isVerticalTabToggle= */ true);
        }
    }

    void suppressTabStrip(boolean suppress) {
        Log.i(
                "HeliumTabLayout",
                "Helium: tab strip suppress request old=" + mTabStripSuppressed
                        + " new=" + suppress
                        + " height=" + mTabStripHeight);
        if (mTabStripSuppressed == suppress) {
            forceVisibilityRefresh();
            return;
        }

        mTabStripSuppressed = suppress;
        requestTransition(/* isVerticalTabToggle= */ true);
    }
"""
MANAGER_SCENE_SUPPRESSION_MARKER = "Helium: suppress the duplicate top toolbar scene layer on old-android."
MANAGER_SCENE_SUPPRESSION_OLD = """    private void updateToolbarSceneLayerSuppression() {
        mSuppressToolbarSceneLayerSupplier.set(mIsXrFsm || mIsVerticalTabsHiddenDueToNarrow);
    }
"""
MANAGER_SCENE_SUPPRESSION_LEGACY = """    private void updateToolbarSceneLayerSuppression() {
        // Helium: suppress the top toolbar scene layer for bottom address bar.
        mSuppressToolbarSceneLayerSupplier.set(
                mIsXrFsm
                        || mIsVerticalTabsHiddenDueToNarrow
                        || mToolbarPositionSupplier.get() == ControlsPosition.BOTTOM);
    }
"""
MANAGER_SCENE_SUPPRESSION_NEW = """    private void updateToolbarSceneLayerSuppression() {
        // Helium: suppress the duplicate top toolbar scene layer on old-android.
        mSuppressToolbarSceneLayerSupplier.set(
                mIsXrFsm
                        || mIsVerticalTabsHiddenDueToNarrow
                        || mToolbarPositionSupplier.get() == ControlsPosition.BOTTOM
                        || mIsTablet);
    }
"""
MANAGER_METHOD_ANCHOR = """    /** Call to tear down all of the toolbar dependencies. */
"""
MANAGER_METHODS = f"""    private boolean shouldHideDesktopTabStrip() {{
        return ContextUtils.getAppSharedPreferences()
                .getBoolean("{MANAGER_PREF_KEY}", false);
    }}

    private void syncOldAndroidTabStripState() {{
        syncOldAndroidTabStripState(null);
    }}

    private void syncOldAndroidTabStripState(@Nullable @ControlsPosition Integer positionOverride) {{
        boolean hideTabStrip = shouldHideDesktopTabStrip();
        boolean toolbarAtBottom =
                positionOverride != null
                        ? positionOverride == ControlsPosition.BOTTOM
                        : mBrowserControlsSizer.getControlsPosition() == ControlsPosition.BOTTOM;
        // Bottom-toolbar mode changes the tab strip position, not its visibility.
        boolean suppressTabStrip = hideTabStrip;
        int targetHeight = suppressTabStrip ? 0 : mToolbarLayout.getTabStripHeightFromResource();
        {MANAGER_LAYOUT_DIAGNOSTIC}
        if (mToolbar.getTabStripTransitionCoordinator() != null) {{
            mToolbar.getTabStripTransitionCoordinator().suppressTabStrip(suppressTabStrip);
            mToolbar.getTabStripTransitionCoordinator().forceOldAndroidVisibilityRefresh();
        }}
        mTabStripTopControlLayer.set(targetHeight);
        mTopControlsStacker.requestLayerUpdateSync(/* requireAnimate= */ false);
        mControlContainer.getView().post(() -> {{
            if (mToolbar.getTabStripTransitionCoordinator() != null) {{
                mToolbar.getTabStripTransitionCoordinator().suppressTabStrip(suppressTabStrip);
                mToolbar.getTabStripTransitionCoordinator().forceOldAndroidVisibilityRefresh();
            }}
            mTabStripTopControlLayer.set(targetHeight);
            mTopControlsStacker.requestLayerUpdateSync(/* requireAnimate= */ false);
            mControlContainer.getView().requestLayout();
        }});
    }}

    @Override
    public void onSharedPreferenceChanged(SharedPreferences preferences, @Nullable String key) {{
        if ("{MANAGER_PREF_KEY}".equals(key)) {{
            // Helium: restore the web content viewport when the tab strip is hidden.
            updateBottomToolbarApplicationInset();
            syncOldAndroidTabStripState(null);
        }}
    }}

"""
MANAGER_MARKER = "private boolean shouldHideDesktopTabStrip()"
TAB_OR_MODEL_CHANGED_MARKER = "Helium: resync old-android tab strip after tab or NTP change."
TAB_OR_MODEL_CHANGED_OLD = """    private void onTabOrModelChanged() {
        mToolbar.onTabOrModelChanged();
        checkIfNtpLoaded();
    }
"""
TAB_OR_MODEL_CHANGED_NEW = """    private void onTabOrModelChanged() {
        mToolbar.onTabOrModelChanged();
        checkIfNtpLoaded();
        // Helium: resync old-android tab strip after tab or NTP change.
        syncOldAndroidTabStripState(null);
    }
"""


def patch_tab_or_model_changed(root: Path) -> bool:
    path = root / TOOLBAR_MANAGER
    text = path.read_text(encoding="utf-8")
    if TAB_OR_MODEL_CHANGED_MARKER in text:
        return False
    if TAB_OR_MODEL_CHANGED_OLD not in text:
        return False
    path.write_text(text.replace(TAB_OR_MODEL_CHANGED_OLD, TAB_OR_MODEL_CHANGED_NEW, 1), encoding="utf-8")
    return True


def patch_tab_strip_always_hidden(root: Path) -> bool:
    path = root / TOOLBAR_MANAGER
    if not path.is_file():
        raise SystemExit(f"Expected Chromium file not found: {path}")
    text = path.read_text(encoding="utf-8")
    method_start = text.find("    private boolean shouldHideDesktopTabStrip() {\n")
    if method_start < 0:
        return False
    method_end = text.find(MANAGER_METHOD_ANCHOR, method_start)
    if method_end < 0:
        raise SystemExit(f"Expected shouldHideDesktopTabStrip end anchor in {path}")
    changed = False
    if text[method_start:method_end] != MANAGER_METHODS:
        text = text[:method_start] + MANAGER_METHODS + text[method_end:]
        changed = True
    no_arg_method = "    private void syncOldAndroidTabStripState() {\n        syncOldAndroidTabStripState(null);\n    }\n\n"
    parameter_method = "    private void syncOldAndroidTabStripState(@Nullable @ControlsPosition Integer positionOverride) {\n"
    if no_arg_method not in text and parameter_method in text:
        text = text.replace(parameter_method, no_arg_method + parameter_method, 1)
        changed = True
    if not changed:
        return False
    path.write_text(text, encoding="utf-8")
    return True


TABSTRIP_LAYER = Path(
    "chrome/browser/ui/android/tabstrip/java/src/org/chromium/chrome/browser/tabstrip/"
    "TabStripTopControlLayer.java"
)
TABSTRIP_SCENE_LAYER = Path(
    "chrome/android/java/src/org/chromium/chrome/browser/compositor/scene_layer/"
    "TabStripSceneLayer.java"
)
TOOLBAR_CONTAINER = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/top/"
    "ToolbarControlContainer.java"
)
TOOLBAR_BUTTON_GESTURE_MARKER = "Helium: preserve tab-count button touch sequence."
TOOLBAR_BUTTON_GESTURE_OLD = """    private boolean mIsTabStripInputViewGesture;
"""
TOOLBAR_BUTTON_GESTURE_NEW = """    private boolean mIsTabStripInputViewGesture;
    // Helium: preserve a tab-count button gesture for normal child dispatch.
    private boolean mIsTabSwitcherButtonGesture;
"""
TOOLBAR_TOP_TOUCH_MARKER = "Helium: pass touches below the top toolbar to WebContents."
TOOLBAR_HEIGHT_MARKER = "Helium: constrain old-android bottom toolbar to one row."
TOOLBAR_HEIGHT_ON_MEASURE_OLD = """        super.onMeasure(widthMeasureSpec, heightMeasureSpec);

        if (ChromeFeatureList.sDebugToolbarPositioning.isEnabled()) {"""
TOOLBAR_HEIGHT_ON_MEASURE_NEW = """        super.onMeasure(widthMeasureSpec, heightMeasureSpec);
        // Helium: constrain old-android bottom toolbar to one row.
        if (mToolbarHairline != null
                && ((CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams()).anchorGravity
                        == Gravity.TOP) {
            int oneRowHeight = mToolbarLayoutHeight + getToolbarHairlineHeight();
            setMeasuredDimension(getMeasuredWidth(), oneRowHeight);
            setMinimumHeight(oneRowHeight);
        }

        if (ChromeFeatureList.sDebugToolbarPositioning.isEnabled()) {"""
TOOLBAR_HEIGHT_ON_MEASURE_CURRENT = """        super.onMeasure(widthMeasureSpec, heightMeasureSpec);
        // Helium: constrain old-android bottom toolbar to one row.
        if (mToolbarHairline != null
                && ((CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams()).anchorGravity
                        == Gravity.TOP) {
            int oneRowHeight = mToolbarLayoutHeight + getToolbarHairlineHeight();
            setMeasuredDimension(getMeasuredWidth(), oneRowHeight);
            setMinimumHeight(oneRowHeight);
        }

        if (ChromeFeatureList.sDebugToolbarPositioning.isEnabled()) {"""
TOOLBAR_HEIGHT_ON_MEASURE_STALE = """        super.onMeasure(widthMeasureSpec, heightMeasureSpec);
        // Helium: constrain old-android bottom toolbar to one row.
        if (mToolbarHairline != null
                && ((CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams()).anchorGravity
                        == Gravity.TOP) {
            int oneRowHeight = mToolbarLayoutHeight + getToolbarHairlineHeight();
            setMeasuredDimension(getMeasuredWidth(), oneRowHeight);
            setMinimumHeight(oneRowHeight);
        }

        if (ChromeFeatureList.sDebugToolbarPositioning.isEnabled()) {"""
TOOLBAR_HEIGHT_ON_SIZE_OLD = """        if (newH != oldH && mHeightChangedSupplier != null) {
            mHeightChangedSupplier.set(newH);
        }
"""
TOOLBAR_HEIGHT_ON_SIZE_NEW = """        if (newH != oldH && mHeightChangedSupplier != null) {
            int reportedHeight = newH;
            if (mToolbarHairline != null
                    && ((CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams()).anchorGravity
                            == Gravity.TOP) {
                reportedHeight = mToolbarLayoutHeight + getToolbarHairlineHeight();
            }
            mHeightChangedSupplier.set(reportedHeight);
        }
"""
MINI_ORIGIN_SUPPRESSION_MARKER = "Helium: keep toolbar scene layer suppressed on old-android."
MINI_ORIGIN_SUPPRESSION_OLD = "mSuppressToolbarSceneLayerSupplier.set(false);"
MINI_ORIGIN_SUPPRESSION_COMMENT = "// Helium: keep toolbar scene layer suppressed on old-android."
MINI_ORIGIN_SUPPRESSION_STATE = "mSuppressToolbarSceneLayerSupplier.set(mShowingMiniOriginBar.getAsBoolean());"
BOTTOM_CONTROLS_OFFSET_MARKER = "Helium: reserve bottom tab strip above the bottom controls scene."
BOTTOM_CONTROLS_OFFSET_LEGACY = """    // Helium: reserve bottom tab strip above the bottom controls scene.
    private void setYOffset(int yOffset) {
        boolean bottomToolbar =
                mBrowserControlsStateProvider.getControlsPosition()
                        == BrowserControlsStateProvider.ControlsPosition.BOTTOM;
        int effectiveYOffset = bottomToolbar
                ? yOffset + mContext.getResources().getDimensionPixelSize(
                        org.chromium.chrome.browser.toolbar.R.dimen.tab_strip_height)
                : yOffset;
        Log.i(
                "TabStripLayer",
                "bottom controls scene offset raw=" + yOffset
                        + " effective=" + effectiveYOffset
                        + " bottom=" + bottomToolbar);
        int oldYOffset = mModel.get(BottomControlsProperties.Y_OFFSET);
        mModel.set(BottomControlsProperties.Y_OFFSET, effectiveYOffset);
"""
BOTTOM_CONTROLS_OFFSET_IMPORT = "import org.chromium.base.Log;\n"
BOTTOM_CONTROLS_OFFSET_CONTEXT_IMPORT = "import org.chromium.base.ContextUtils;\n"
OVERLAY_ORDER_MARKER = "Helium: keep the tab strip in front of the toolbar scene on old-android."
OVERLAY_ORDER_LEGACY_MARKER = "Helium: place the bottom controls scene below the tab strip on old-android."
OVERLAY_ORDER_OLD = """                    StripLayoutHelperManager.class,
                    // The Bookmark Bar will appear to move behind the toolbar during animation.
                    BookmarkBarSceneLayer.class,
                    ReadAloudMiniPlayerSceneLayer.class,
                    TopToolbarOverlayCoordinator.class,
                    // StripLayoutHelperManager should be updated before
                    // ScrollingBottomViewSceneLayer Since ScrollingBottomViewSceneLayer change
                    // the container size, it causes relocation tab strip scene layer.
                    ScrollingBottomViewSceneLayer.class,
"""
BOTTOM_SCENE_VISIBILITY_MARKER = "Helium: keep the native bottom controls scene enabled on old-android."
BOTTOM_SCENE_VISIBILITY_LEGACY_MARKER = "Helium: do not draw duplicate bottom controls scene on old-android."
BOTTOM_SCENE_VISIBILITY_OLD = """    public boolean isSceneOverlayTreeShowing() {
        // If the offset is greater than the toolbar's height, don't draw the layer.
        return mIsVisible && mCurrentYOffsetPx < mBottomView.getHeight() - mTopShadowHeightPx;
    }
"""
BOTTOM_SCENE_VISIBILITY_NEW = """    // Helium: keep the native bottom controls scene enabled on old-android.
    public boolean isSceneOverlayTreeShowing() {
        return mIsVisible && mCurrentYOffsetPx < mBottomView.getHeight() - mTopShadowHeightPx;
    }
"""
OVERLAY_ORDER_NEW = """                    // Helium: keep the tab strip in front of the toolbar scene on old-android.
                    ScrollingBottomViewSceneLayer.class,
                    TopToolbarOverlayCoordinator.class,
                    StripLayoutHelperManager.class,
                    // The Bookmark Bar will appear to move behind the toolbar during animation.
                    BookmarkBarSceneLayer.class,
                    ReadAloudMiniPlayerSceneLayer.class,
"""
OVERLAY_ORDER_LEGACY = """                    // Helium: place the bottom controls scene below the tab strip on old-android.
                    ScrollingBottomViewSceneLayer.class,
                    StripLayoutHelperManager.class,
                    // The Bookmark Bar will appear to move behind the toolbar during animation.
                    BookmarkBarSceneLayer.class,
                    ReadAloudMiniPlayerSceneLayer.class,
                    TopToolbarOverlayCoordinator.class,
"""
BOTTOM_CONTROLS_OFFSET_OLD = """    private void setYOffset(int yOffset) {
        int oldYOffset = mModel.get(BottomControlsProperties.Y_OFFSET);
        mModel.set(BottomControlsProperties.Y_OFFSET, yOffset);
"""
BOTTOM_CONTROLS_OFFSET_NEW = """    // Helium: reserve bottom tab strip above the bottom controls scene.
    private void setYOffset(int yOffset) {
        boolean bottomToolbar =
                getBrowserControls().getControlsPosition()
                        == BrowserControlsStateProvider.ControlsPosition.BOTTOM;
        Context context =
                mWindowAndroid.getContext() != null ? mWindowAndroid.getContext().get() : null;
        int tabStripHeight =
                context == null
                        ? 0
                        : context.getResources().getDimensionPixelSize(
                                org.chromium.chrome.browser.toolbar.R.dimen.tab_strip_height);
        boolean hideTabStrip =
                ContextUtils.getAppSharedPreferences().getBoolean("hide_desktop_tab_strip", false);
        int effectiveYOffset = bottomToolbar && !hideTabStrip ? yOffset + tabStripHeight : yOffset;
        Log.i(
                "TabStripLayer",
                "bottom controls scene offset raw=" + yOffset
                        + " effective=" + effectiveYOffset
                        + " tabHeight=" + tabStripHeight
                        + " bottom=" + bottomToolbar);
        int oldYOffset = mModel.get(BottomControlsProperties.Y_OFFSET);
        mModel.set(BottomControlsProperties.Y_OFFSET, effectiveYOffset);
"""
MINI_ORIGIN_ANIMATION_SUPPRESSION_STATE = """            mSuppressToolbarSceneLayerSupplier.set(
                    translation != 0 || mShowingMiniOriginBar.getAsBoolean());"""
TOOLBAR_TOP_TOUCH_METHOD = """    private boolean isOutsideTopToolbarView(MotionEvent e) {
        if (mToolbarView == null || mToolbar == null) return false;

        int[] containerLocation = new int[2];
        int[] toolbarLocation = new int[2];
        getLocationOnScreen(containerLocation);
        mToolbarView.getLocationOnScreen(toolbarLocation);
        boolean toolbarAtBottom = toolbarLocation[1] > containerLocation[1];
        if (toolbarAtBottom) return false;

        float rawY = e.getRawY();
        return rawY < toolbarLocation[1]
                || rawY >= toolbarLocation[1] + mToolbarView.getHeight();
    }
"""
TOOLBAR_BOTTOM_HIT_MARKER = "Helium: bottom toolbar tab-strip hit testing."
TOOLBAR_BOTTOM_HIT_OLD = """        int tabStripHeight = mToolbar.getTabStripHeight();
        return tabStripHeight != 0 && e.getY() <= tabStripHeight;"""
TOOLBAR_BOTTOM_HIT_PREVIOUS = """        int tabStripHeight = mToolbar.getTabStripHeight();
        if (tabStripHeight == 0) return false;
        int[] location = new int[2];
        getLocationOnScreen(location);
        int top = location[1];
        int bottom = top + getHeight();
        int eventY = (int) e.getRawY();
        boolean bottomHit = eventY >= top && eventY < top + tabStripHeight;
        Log.i(
                "HeliumToolbarTouch",
                "down=%b rawY=%d localY=%.1f containerTop=%d bottom=%d height=%d tabHeight=%d bottomHit=%b",
                e.getActionMasked() == MotionEvent.ACTION_DOWN,
                eventY,
                e.getY(),
                top,
                bottom,
                getHeight(),
                tabStripHeight,
                bottomHit);
        // Helium: the bottom toolbar's tab strip is drawn at the container's top edge.
        if (bottomHit) return true;
        return e.getY() <= tabStripHeight;
    }

    private boolean isOnTabSwitcherButton(MotionEvent e) {
        View button = findViewById(R.id.tab_switcher_button);
        if (button == null
                || button.getVisibility() != VISIBLE
                || !button.isShown()
                || !button.isClickable()) {
            return false;
        }
        int[] location = new int[2];
        button.getLocationOnScreen(location);
        boolean hit = e.getRawX() >= location[0]
                && e.getRawX() < location[0] + button.getWidth()
                && e.getRawY() >= location[1]
                && e.getRawY() < location[1] + button.getHeight();
        if (e.getActionMasked() == MotionEvent.ACTION_DOWN) {
            Log.i(
                    "HeliumToolbarTouch",
                    "tab-button raw=%.1f,%.1f rect=%d,%d,%d,%d hit=%b clickable=%b",
                    e.getRawX(),
                    e.getRawY(),
                    location[0],
                    location[1],
                    button.getWidth(),
                    button.getHeight(),
                    hit,
                    button.isClickable());
        }
        return hit;
    }"""
TOOLBAR_BOTTOM_HIT_LEGACY = """        int tabStripHeight = mToolbar.getTabStripHeight();
        if (tabStripHeight == 0) return false;
        int[] location = new int[2];
        getLocationOnScreen(location);
        int top = location[1];
        int bottom = top + getHeight();
        int eventY = (int) e.getRawY();
        // Helium: bottom toolbar tab strip is drawn at the lower edge of the container.
        if (eventY >= bottom - tabStripHeight && eventY < bottom) return true;
        return e.getY() <= tabStripHeight;
    }
"""
TOOLBAR_BOTTOM_HIT_POSITION_OLD = """        int action = e.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
"""

TOOLBAR_BOTTOM_HIT_NEW = """        int tabStripHeight = mToolbar.getTabStripHeight();
        boolean bottomToolbar = mToolbarView != null
                && mToolbarView.getTop() >= tabStripHeight;
        if (!bottomToolbar) return false;

        int action = e.getActionMasked();
        if (action == MotionEvent.ACTION_DOWN) {
            mIsTabSwitcherButtonGesture = isOnTabSwitcherButton(e);
        }
        boolean tabSwitcherButtonGesture = mIsTabSwitcherButtonGesture;
        if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
            mIsTabSwitcherButtonGesture = false;
        }
        if (tabSwitcherButtonGesture) return false;

        int tabStripHeight = mToolbar.getTabStripHeight();
        if (tabStripHeight == 0) return false;
        int[] location = new int[2];
        getLocationOnScreen(location);
        int top = location[1];
        int bottom = top + getHeight();
        int eventY = (int) e.getRawY();
        boolean bottomHit = eventY >= top && eventY < top + tabStripHeight;
        boolean tabSwitcherButtonHit = bottomHit && isOnTabSwitcherButton(e);
        Log.i(
                "HeliumToolbarTouch",
                "down=%b rawY=%d localY=%.1f containerTop=%d bottom=%d height=%d tabHeight=%d bottomHit=%b tabButtonHit=%b",
                e.getActionMasked() == MotionEvent.ACTION_DOWN,
                eventY,
                e.getY(),
                top,
                bottom,
                getHeight(),
                tabStripHeight,
                bottomHit,
                tabSwitcherButtonHit);
        // Helium: the bottom toolbar's tab strip is drawn at the container's top edge. Keep the
        // tab-count button in normal View dispatch so it can open the tab switcher.
        if (bottomHit && !tabSwitcherButtonHit) return true;
        return e.getY() <= tabStripHeight;
    }

    private boolean isOnTabSwitcherButton(MotionEvent e) {
        View button = findViewById(R.id.tab_switcher_button);
        if (button == null
                || button.getVisibility() != VISIBLE
                || !button.isShown()
                || !button.isClickable()) {
            return false;
        }
        int[] location = new int[2];
        button.getLocationOnScreen(location);
        boolean hit = e.getRawX() >= location[0]
                && e.getRawX() < location[0] + button.getWidth()
                && e.getRawY() >= location[1]
                && e.getRawY() < location[1] + button.getHeight();
        if (e.getActionMasked() == MotionEvent.ACTION_DOWN) {
            Log.i(
                    "HeliumToolbarTouch",
                    "tab-button raw=%.1f,%.1f rect=%d,%d,%d,%d hit=%b clickable=%b",
                    e.getRawX(),
                    e.getRawY(),
                    location[0],
                    location[1],
                    button.getWidth(),
                    button.getHeight(),
                    hit,
                    button.isClickable());
        }
        return hit;
    }"""
COMPOSITOR_TOUCH_MARKER = "Helium: compositor touch dispatch diagnostics."
COMPOSITOR_INTERCEPT_MARKER = "Helium: compositor touch intercept diagnostics."
COMPOSITOR_TOUCH_NEW = """        // Helium: compositor touch dispatch diagnostics.
        boolean fallbackHandled = false;
        if (!handled && mLayoutManager != null) {
            if (e.getActionMasked() == MotionEvent.ACTION_DOWN) {
                fallbackHandled = mLayoutManager.onInterceptMotionEvent(
                        e, mIsKeyboardShowing, EventType.TOUCH);
            }
            if (fallbackHandled || e.getActionMasked() != MotionEvent.ACTION_DOWN) {
                fallbackHandled |= mLayoutManager.onTouchEvent(e);
            }
        }
        handled |= fallbackHandled;
        if (e.getActionMasked() == MotionEvent.ACTION_DOWN) {
            android.util.Log.i(
                    "HeliumCompositorTouch",
                    String.format(
                            "dispatch down raw=%.1f,%.1f local=%.1f,%.1f handled=%b fallback=%b",
                            e.getRawX(), e.getRawY(), e.getX(), e.getY(), handled, fallbackHandled));
        }
"""
COMPOSITOR_INTERCEPT_NEW = """        // Helium: compositor touch intercept diagnostics.
        boolean intercepted = mLayoutManager != null
                && mLayoutManager.onInterceptMotionEvent(e, mIsKeyboardShowing, EventType.TOUCH);
        if (e.getActionMasked() == MotionEvent.ACTION_DOWN) {
            android.util.Log.i(
                    "HeliumCompositorTouch",
                    String.format(
                            "intercept down raw=%.1f,%.1f local=%.1f,%.1f intercepted=%b layout=%b",
                            e.getRawX(), e.getRawY(), e.getX(), e.getY(), intercepted,
                            mLayoutManager != null));
        }
        return intercepted;
"""
COMPOSITOR_CONSUME_MARKER = "Helium: compositor touch consume diagnostics."
COMPOSITOR_CONSUME_NEW = """        // Helium: compositor touch consume diagnostics.
        boolean consumed = mLayoutManager != null && mLayoutManager.onTouchEvent(e);
        if (e.getActionMasked() == MotionEvent.ACTION_DOWN) {
            android.util.Log.i(
                    "HeliumCompositorTouch",
                    String.format(
                            "consume down raw=%.1f,%.1f local=%.1f,%.1f consumed=%b",
                            e.getRawX(), e.getRawY(), e.getX(), e.getY(), consumed));
        }
"""
COMPOSITOR_INTERCEPT_OLD = """        return mLayoutManager.onInterceptMotionEvent(e, mIsKeyboardShowing, EventType.TOUCH);
"""
COMPOSITOR_CONSUME_OLD = """        boolean consumed = mLayoutManager != null && mLayoutManager.onTouchEvent(e);
        mEventOffsetHandler.onTouchEvent(e);
"""
COMPOSITOR_TOUCH_PATH = Path("chrome/android/java/src/org/chromium/chrome/browser/compositor/CompositorViewHolder.java")
STRIP_MANAGER = Path(
    "chrome/android/java/src/org/chromium/chrome/browser/compositor/overlays/strip/"
    "StripLayoutHelperManager.java"
)
TABSTRIP_TOP_HEIGHT_MARKER = "Helium: exclude the bottom tab strip from top controls height."
TABSTRIP_TOP_HEIGHT_OLD = """    public int getTopControlHeight() {
        return mSupplier.get();
    }
"""
TABSTRIP_TOP_HEIGHT_NEW = """    public int getTopControlHeight() {
        // The tab strip is rendered at the bottom in bottom-toolbar mode and must not reserve
        // top content space through TopControlsStacker.
        return mBrowserControls.getControlsPosition() == ControlsPosition.BOTTOM
                ? 0
                : mSupplier.get();
    }
"""
TABSTRIP_VISIBILITY_MARKER = "Helium: bottom tab strip is not a top control."
TABSTRIP_VISIBILITY_OLD = """    public int getTopControlVisibility() {
        if (mTransitionState != null) {
"""
TABSTRIP_VISIBILITY_NEW = """    public int getTopControlVisibility() {
        if (mTransitionState != null) {
            return mTransitionState.visibility;
        }

        if (mBrowserControls.getControlsPosition() == ControlsPosition.BOTTOM) {
            return TopControlVisibility.HIDDEN;
        }
        return getTopControlHeight() > 0
                ? TopControlVisibility.VISIBLE
                : TopControlVisibility.HIDDEN;
    }
"""
TABSTRIP_BOTTOM_MARKER = "Helium: old-android positions the visible tab strip beside the bottom toolbar."
TABSTRIP_BOTTOM_COORDINATE_OLD = "                yOffset = mPositionToolbarLocation[1] - mPositionCompositorLocation[1];"
TABSTRIP_BOTTOM_COORDINATE_NEW = "                yOffset = mPositionToolbarLocation[1] - mPositionCompositorLocation[1] - effectiveHeight;"
TABSTRIP_BOTTOM_OLD = """        int effectiveHeight = getTopControlHeight();
"""
TABSTRIP_BOTTOM_PREVIOUS = """        int effectiveHeight = getTopControlHeight();
        if (mBrowserControls.getControlsPosition() == ControlsPosition.BOTTOM) {
            effectiveHeight = mBrowserControls.getBottomControlsHeight();
            yOffset = mBrowserControls.getBottomControlOffset() + effectiveHeight;
        }
        Log.i(
"""
TABSTRIP_BOTTOM_PREVIOUS_COMPACT = """        int effectiveHeight = getTopControlHeight();
        if (mBrowserControls.getControlsPosition() == ControlsPosition.BOTTOM) {
            effectiveHeight = mBrowserControls.getBottomControlsHeight();
        }
"""
TABSTRIP_BOTTOM_NEW = """        int effectiveHeight = getTopControlHeight();
        if (mBrowserControls.getControlsPosition() == ControlsPosition.BOTTOM) {
            // Helium: place the visible tab strip above the bottom-anchored toolbar.
            effectiveHeight = mSupplier.get();
            if (mPositionToolbar != null && mPositionCompositor != null
                    && mPositionToolbar.isLaidOut() && mPositionCompositor.isLaidOut()
                    && mPositionToolbar.isAttachedToWindow() && mPositionCompositor.isAttachedToWindow()) {
                mPositionToolbar.getLocationOnScreen(mPositionToolbarLocation);
                mPositionCompositor.getLocationOnScreen(mPositionCompositorLocation);
                yOffset = mPositionToolbarLocation[1] - mPositionCompositorLocation[1] - effectiveHeight;
            }
        }
        Log.i(
                TAG,
                "old-android tab layer position=%s height=%d yOffset=%d topOffset=%d bottomHeight=%d bottomOffset=%d",
                mBrowserControls.getControlsPosition() == ControlsPosition.BOTTOM ? "BOTTOM" : "TOP",
                effectiveHeight,
                yOffset,
                mBrowserControls.getTopControlOffset(),
                mBrowserControls.getBottomControlsHeight(),
                mBrowserControls.getBottomControlOffset());
"""
POSITIONING_FIELDS = """    // Helium: observe real view coordinates rather than the control container/root.
    private android.view.@Nullable View mPositionToolbar;
    private android.view.@Nullable View mPositionCompositor;
    private int mPositionLastY = Integer.MIN_VALUE;
    private int mPositionLastHeight = Integer.MIN_VALUE;
    private int mPositionStackerOffset;
    private final int[] mPositionToolbarLocation = new int[2];
    private final int[] mPositionCompositorLocation = new int[2];
    private final android.view.ViewTreeObserver.OnPreDrawListener mPositionPreDraw =
            this::updateOldAndroidPositionBeforeDraw;

    private boolean updateOldAndroidPositionBeforeDraw() {
        if (mPositionToolbar != null && mPositionCompositor != null
                && mBrowserControls.getControlsPosition() == ControlsPosition.BOTTOM
                && mPositionToolbar.isLaidOut() && mPositionCompositor.isLaidOut()
                && mPositionToolbar.isAttachedToWindow() && mPositionCompositor.isAttachedToWindow()) {
            mPositionToolbar.getLocationOnScreen(mPositionToolbarLocation);
            mPositionCompositor.getLocationOnScreen(mPositionCompositorLocation);
            int y = mPositionToolbarLocation[1] - mPositionCompositorLocation[1] - mSupplier.get();
            if (y != mPositionLastY || mSupplier.get() != mPositionLastHeight) {
                mPositionLastY = y;
                mPositionLastHeight = mSupplier.get();
                org.chromium.base.Log.i(
                        "TabStripLayer",
                        "position toolbarY=" + mPositionToolbarLocation[1]
                                + " compositorY=" + mPositionCompositorLocation[1]
                                + " y=" + y + " height=" + mSupplier.get()
                                + " stacker=" + mPositionStackerOffset
                                + " bottom=" + (mBrowserControls.getControlsPosition() == ControlsPosition.BOTTOM));
                updateSceneLayerOffset(mPositionStackerOffset);
            }
        }
        return true;
    }
    private final android.view.View.OnAttachStateChangeListener mPositionAttachListener =
            new android.view.View.OnAttachStateChangeListener() {
                @Override
                public void onViewAttachedToWindow(android.view.View view) {
                    view.getViewTreeObserver().addOnPreDrawListener(mPositionPreDraw);
                }

                @Override
                public void onViewDetachedFromWindow(android.view.View view) {
                    if (view.getViewTreeObserver().isAlive()) {
                        view.getViewTreeObserver().removeOnPreDrawListener(mPositionPreDraw);
                    }
                }
            };

    /** Configure views used to position the bottom tab strip in compositor coordinates. */
    public void setOldAndroidPositionViews(android.view.View toolbar, android.view.@Nullable View compositor) {
        clearOldAndroidPositionViews();
        mPositionToolbar = toolbar;
        mPositionCompositor = compositor;
        mPositionLastY = Integer.MIN_VALUE;
        mPositionLastHeight = Integer.MIN_VALUE;
        if (compositor != null) {
            compositor.addOnAttachStateChangeListener(mPositionAttachListener);
            if (compositor.isAttachedToWindow()) {
                compositor.getViewTreeObserver().addOnPreDrawListener(mPositionPreDraw);
            }
        }
    }

    private void clearOldAndroidPositionViews() {
        if (mPositionCompositor != null) {
            mPositionCompositor.removeOnAttachStateChangeListener(mPositionAttachListener);
            if (mPositionCompositor.getViewTreeObserver().isAlive()) {
                mPositionCompositor.getViewTreeObserver().removeOnPreDrawListener(mPositionPreDraw);
            }
        }
        mPositionToolbar = null;
        mPositionCompositor = null;
    }

"""
POSITION_MANAGER_CALL = """            mTabStripTopControlLayer.setOldAndroidPositionViews(
                    mToolbarLayout, mActivity.findViewById(R.id.compositor_view_holder));
"""
POSITION_OLD_COORDINATES = """            int[] controlLocation = new int[2];
            int[] rootLocation = new int[2];
            mControlContainer.getView().getLocationOnScreen(controlLocation);
            mControlContainer.getView().getRootView().getLocationOnScreen(rootLocation);
            yOffset = controlLocation[1] - rootLocation[1] - effectiveHeight;
"""


def patch_position_views(root: Path) -> bool:
    """Upgrade both clean sources and the previous container/root hotfix."""
    manager_path = root / TOOLBAR_MANAGER
    manager = manager_path.read_text(encoding="utf-8")
    if POSITION_MANAGER_CALL not in manager:
        if manager.count(MANAGER_NATIVE_INIT_OLD) != 1:
            raise SystemExit(f"Position configuration anchor not found in {manager_path}")
        manager = manager.replace(MANAGER_NATIVE_INIT_OLD, POSITION_MANAGER_CALL + MANAGER_NATIVE_INIT_OLD, 1)
        manager_path.write_text(manager, encoding="utf-8")
        manager_changed = True
    else:
        manager_changed = False

    path = root / TABSTRIP_LAYER
    text = path.read_text(encoding="utf-8")
    original = text
    text = text.replace("@Nullable android.view.View", "android.view.@Nullable View")
    if TABSTRIP_BOTTOM_COORDINATE_OLD in text:
        text = text.replace(
            TABSTRIP_BOTTOM_COORDINATE_OLD, TABSTRIP_BOTTOM_COORDINATE_NEW, 1
        )
    if POSITION_OLD_COORDINATES in text:
        start = TABSTRIP_BOTTOM_NEW.index('            if (mPositionToolbar')
        end = TABSTRIP_BOTTOM_NEW.index('\n        }\n        Log.i(', start)
        text = text.replace(POSITION_OLD_COORDINATES, TABSTRIP_BOTTOM_NEW[start:end] + '\n', 1)
    if 'private android.view.@Nullable View mPositionToolbar;' not in text:
        anchor = '    /** Destroy the instance and remove all dependencies. */\n'
        if text.count(anchor) != 1:
            raise SystemExit(f"Position fields anchor not found in {path}")
        text = text.replace(anchor, POSITIONING_FIELDS + anchor, 1)
        destroy = '    public void destroy() {\n'
        text = text.replace(destroy, destroy + '        clearOldAndroidPositionViews();\n', 1)
        callback = '    public void onBrowserControlsOffsetUpdate(int layerYOffset, boolean reachRestingPosition) {\n'
        if text.count(callback) != 1:
            raise SystemExit(f"Position callback anchor not found in {path}")
        text = text.replace(callback, callback + '        mPositionStackerOffset = layerYOffset;\n', 1)
    if (
        "mPositionToolbarLocation[1] - mPositionCompositorLocation[1] - effectiveHeight" not in text
        and "yOffset = toolbarLocation[1] - compositorLocation[1] - effectiveHeight;" not in text
    ):
        raise SystemExit(f"Position formula anchor not found in {path}")
    if text != original:
        path.write_text(text, encoding="utf-8")
    return manager_changed or text != original


STRIP_VISIBILITY_MARKER = "Helium: keep the bottom tab strip visible across page layouts."
STRIP_VISIBILITY_OLD = """    public boolean isSceneOverlayTreeShowing() {
        // TODO(mdjones): This matches existing behavior but can be improved to return false if
        // the browser controls offset is equal to the browser controls height.
        return (getStripVisibilityStateSupplier().get() & StripVisibilityState.OBSCURED) == 0;
    }
"""
STRIP_VISIBILITY_NEW = """    // Helium: keep the bottom tab strip visible across page layouts.
    public boolean isSceneOverlayTreeShowing() {
        @StripVisibilityState int state = getStripVisibilityStateSupplier().get();
        boolean bottomToolbar =
                mBrowserControlsStateProvider.getControlsPosition()
                        == BrowserControlsStateProvider.ControlsPosition.BOTTOM;
        if (bottomToolbar && mScrollableStripHeight > 0) {
            if (mEventFilter != null && isOldAndroidTabStripInteractive()) {
                mEventFilter.setEventArea(mStripFilterArea);
            }
            return true;
        }
        return (state & StripVisibilityState.OBSCURED) == 0;
    }

"""
STRIP_INTERACTIVE_OBSERVER_OLD = """                    mEventFilter.setEventArea(
                            state == StripVisibilityState.VISIBLE ? mStripFilterArea : null);
"""
STRIP_INTERACTIVE_METHOD = """    // Helium: bottom-toolbar tabs remain interactive while only the top controls are scrolled.
    private boolean isOldAndroidTabStripInteractive() {
        @StripVisibilityState int state = getStripVisibilityStateSupplier().get();
        if (state == StripVisibilityState.VISIBLE) return true;
        if (mBrowserControlsStateProvider.getControlsPosition()
                        != BrowserControlsStateProvider.ControlsPosition.BOTTOM
                || mScrollableStripHeight <= 0) {
            return false;
        }
        return (state
                        & (StripVisibilityState.HIDDEN_BY_HEIGHT_TRANSITION
                                | StripVisibilityState.HIDDEN_BY_FADE))
                == 0;
    }

"""
STRIP_INTERACTIVE_OBSERVER_NEW = """                    mEventFilter.setEventArea(
                            isOldAndroidTabStripInteractive() ? mStripFilterArea : null);
                    Log.i(
                            "TabStripLayer",
                            "old-android visibility state=%d interactive=%b obscured=%b height=%.1f scrollHeight=%.1f rect=%.1f,%.1f,%.1f,%.1f",
                            state,
                            isOldAndroidTabStripInteractive(),
                            mTabStripObscured,
                            mHeight,
                            mScrollableStripHeight,
                            mStripFilterArea.left,
                            mStripFilterArea.top,
                            mStripFilterArea.right,
                            mStripFilterArea.bottom);
"""
STRIP_EVENT_MARKER = "Helium: confine bottom-toolbar strip events to the visible tab strip."
STRIP_EVENT_OLD = """        mStripFilterArea.set(
                mLeftPadding,
                mTopPadding,
                mWidth - mRightPadding,
                Math.min(getHeight(), visibleViewportOffsetY));
"""
STRIP_EVENT_PREVIOUS = """        // Helium: old-android bottom tab strip event area.
        boolean bottomToolbar =
                mBrowserControlsStateProvider.getControlsPosition()
                        == BrowserControlsStateProvider.ControlsPosition.BOTTOM;
        float eventTop =
                bottomToolbar
                        ? Math.max(0, visibleViewportOffsetY - mHeight)
                        : mTopPadding;
        float eventBottom = bottomToolbar
                ? visibleViewportOffsetY
                : Math.min(getHeight(), visibleViewportOffsetY);
        mStripFilterArea.set(
                mLeftPadding, eventTop, mWidth - mRightPadding, eventBottom);
"""
STRIP_EVENT_LEGACY = """        // Helium: old-android bottom tab strip event area.
        boolean bottomToolbar =
                mBrowserControlsStateProvider.getControlsPosition()
                        == BrowserControlsStateProvider.ControlsPosition.BOTTOM;
        float eventTop =
                bottomToolbar
                        ? Math.max(0, visibleViewportOffsetY - mHeight)
                        : mTopPadding;
        float eventBottom = bottomToolbar ? visibleViewportOffsetY : Math.min(getHeight(), visibleViewportOffsetY);
        mStripFilterArea.set(
                mLeftPadding, eventTop, mWidth - mRightPadding, eventBottom);
"""
STRIP_EVENT_VISIBLE_ONLY_OLD = """        if (mEventFilter != null
                && getStripVisibilityStateSupplier().get() == StripVisibilityState.VISIBLE) {
            mEventFilter.setEventArea(mStripFilterArea);
        }
"""
STRIP_EVENT_VISIBLE_ONLY_NEW = """        if (mEventFilter != null && isOldAndroidTabStripInteractive()) {
            mEventFilter.setEventArea(mStripFilterArea);
        }
"""
STRIP_INTERACTIVE_HEIGHT_OLD = """                && mHeight > 0) {
"""
STRIP_INTERACTIVE_HEIGHT_NEW = """                && mScrollableStripHeight > 0) {
"""
STRIP_INTERACTIVE_HEIGHT_GUARD_OLD = """                || mHeight <= 0) {
"""
STRIP_INTERACTIVE_HEIGHT_GUARD_NEW = """                || mScrollableStripHeight <= 0) {
"""
STRIP_EVENT_HEIGHT_OLD = """                        ? Math.min(getHeight(), mTopPadding + mHeight)
"""
STRIP_EVENT_HEIGHT_NEW = """                        ? Math.min(getHeight(), mTopPadding + mScrollableStripHeight)
"""
STRIP_EVENT_DIAGNOSTIC_OLD = """                    protected boolean isMotionEventInArea(MotionEvent e) {
                        if (super.isMotionEventInArea(e)) return true;
"""
STRIP_EVENT_DIAGNOSTIC_CURRENT_OLD = """                    protected boolean isMotionEventInArea(MotionEvent e) {
                        boolean inArea = super.isMotionEventInArea(e);
"""
STRIP_EVENT_DIAGNOSTIC_BODY = """                        boolean bottomToolbar =
                                mBrowserControlsStateProvider.getControlsPosition()
                                        == BrowserControlsStateProvider.ControlsPosition.BOTTOM;
                        boolean inArea =
                                bottomToolbar
                                        && mScrollableStripHeight > 0
                                        ? mStripFilterArea.contains(
                                                e.getX() / mDensity,
                                                e.getY() / mDensity)
                                        : super.isMotionEventInArea(e);
                        if (e.getActionMasked() == MotionEvent.ACTION_DOWN) {
                            Log.i(
                                    "TabStripLayer",
                                    "old-android event down x=%.1f y=%.1f inArea=%b rect=%.1f,%.1f,%.1f,%.1f",
                                    e.getX() / mDensity,
                                    e.getY() / mDensity,
                                    inArea,
                                    mStripFilterArea.left,
                                    mStripFilterArea.top,
                                    mStripFilterArea.right,
                                    mStripFilterArea.bottom);
                        }
                        if (inArea) return true;
"""
STRIP_EVENT_DIAGNOSTIC_NEW = (
    """                    protected boolean isMotionEventInArea(MotionEvent e) {\n"""
    + STRIP_EVENT_DIAGNOSTIC_BODY
)

STRIP_EVENT_TOUCH_OFFSET_MARKER = "Helium: dispatch bottom tab strip events in strip-local coordinates."
STRIP_EVENT_TOUCH_OFFSET = """                    // Helium: dispatch bottom tab strip events in strip-local coordinates.
                    public boolean onTouchEventInternal(MotionEvent e) {
                        boolean bottomToolbar =
                                mBrowserControlsStateProvider.getControlsPosition()
                                        == BrowserControlsStateProvider.ControlsPosition.BOTTOM;
                        float offsetPx = bottomToolbar ? mBottomTabStripYOffsetDp * mDensity : 0;
                        if (offsetPx == 0) return super.onTouchEventInternal(e);
                        e.offsetLocation(0, -offsetPx);
                        try {
                            return super.onTouchEventInternal(e);
                        } finally {
                            e.offsetLocation(0, offsetPx);
                        }
                    }

"""
STRIP_EVENT_HANDLER_OLD = """        public void onDown(float x, y, int buttons) {
            if (DragDropGlobalState.hasValue()) {
"""
STRIP_EVENT_HANDLER_NEW = """        public void onDown(float x, float y, int buttons) {
            Log.i("TabStripLayer", "old-android handler down x=%.1f y=%.1f", x, y);
            if (DragDropGlobalState.hasValue()) {
"""
STRIP_EVENT_CLICK_OLD = """        public void click(float x, float y, int buttons, int modifiers) {
            if (DragDropGlobalState.hasValue()) {
"""
STRIP_EVENT_CLICK_NEW = """        public void click(float x, float y, int buttons, int modifiers) {
            Log.i("TabStripLayer", "old-android handler click x=%.1f y=%.1f", x, y);
            if (DragDropGlobalState.hasValue()) {
"""
STRIP_POSITION_OFFSET_OLD = """    public void onLayerYOffsetChanged(int yOffsetPx, int visibleHeightPx) {
        float yOffsetDp = yOffsetPx / mDensity;
"""
STRIP_POSITION_OFFSET_NEW = """    public void onLayerYOffsetChanged(int yOffsetPx, int visibleHeightPx) {
        float yOffsetDp = yOffsetPx / mDensity;
        mBottomTabStripYOffsetDp = yOffsetDp;
        onSizeChanged(mWidth, mHeight, mLastVisibleViewportOffsetY, mOrientation);
"""
STRIP_POSITION_FIELD = "    private float mBottomTabStripYOffsetDp;\n"
STRIP_POSITION_FIELD_ANCHOR = "    private float mLastVisibleViewportOffsetY;\n"
STRIP_EVENT_NEW = """        // Helium: confine bottom-toolbar strip events to the visible tab strip.
        boolean bottomToolbar =
                mBrowserControlsStateProvider.getControlsPosition()
                        == BrowserControlsStateProvider.ControlsPosition.BOTTOM;
        float eventBottom =
                bottomToolbar
                        ? Math.min(getHeight(), mTopPadding + mScrollableStripHeight)
                        : Math.min(getHeight(), visibleViewportOffsetY);
        float eventTop = bottomToolbar ? mBottomTabStripYOffsetDp : 0;
        mStripFilterArea.set(
                mLeftPadding,
                mTopPadding + eventTop,
                mWidth - mRightPadding,
                eventBottom + eventTop);
        if (mEventFilter != null && isOldAndroidTabStripInteractive()) {
            mEventFilter.setEventArea(mStripFilterArea);
        }
"""
STRIP_EVENT_LEGACY_BOUNDS = """        mStripFilterArea.set(
                mLeftPadding, mTopPadding, mWidth - mRightPadding, eventBottom);"""
STRIP_POSITION_OFFSET_NORMALIZED = """    @Override
    public void onLayerYOffsetChanged(int yOffsetPx, int visibleHeightPx) {
        float yOffsetDp = yOffsetPx / mDensity;
        mBottomTabStripYOffsetDp = yOffsetDp;
        onSizeChanged(mWidth, mHeight, mLastVisibleViewportOffsetY, mOrientation);
        float visibleHeightDp = visibleHeightPx / mDensity;
"""
STRIP_POSITION_REFRESH_MARKER = "Helium: reset bottom tab strip coordinates when returning to top."
SCENE_PADDING_MARKER = "Helium: bottom tab scene uses zero top padding."
SCENE_SCRIM_MARKER = "Helium: bottom tab scene clears transition scrim every frame."
NATIVE_TAB_SCENE_DIAGNOSTIC_MARKER = "Helium: native tab scene layer geometry diagnostic."
BOTTOM_CONTROLS_BINDER_DIAGNOSTIC_MARKER = "Helium: bottom controls binder geometry diagnostic."
BOTTOM_CONTROLS_BINDER_LOG_IMPORT = "import org.chromium.build.annotations.DoNotStripLogs;\n"
BOTTOM_CONTROLS_BINDER_METHOD_MARKER = "@DoNotStripLogs\n    static void bind("
BOTTOM_CONTROLS_BINDER_ANCHOR = """            view.sceneLayer.setContentHeight(height);
"""
BOTTOM_CONTROLS_BINDER_DIAGNOSTIC = """            // Helium: bottom controls binder geometry diagnostic.
            Log.i(
                    "HeliumTabLayout",
                    "bottom binder height=" + height
                            + " root=" + view.root.getHeight()
                            + " slot=" + bottomControlsView.getHeight()
                            + " rootTop=" + view.root.getTop()
                            + " rootBottom=" + view.root.getBottom());
            org.chromium.chrome.browser.toolbar.ToolbarLayoutFileLogger.append(
                    "bottom binder height=" + height
                            + " root=" + view.root.getHeight()
                            + " slot=" + bottomControlsView.getHeight()
                            + " rootTop=" + view.root.getTop()
                            + " rootBottom=" + view.root.getBottom()
                            + " slotTop=" + bottomControlsView.getTop()
                            + " slotBottom=" + bottomControlsView.getBottom()
                            + " rootTranslationY=" + view.root.getTranslationY()
                            + " rootVisibility=" + view.root.getVisibility());
"""
BOTTOM_CONTROLS_COORDINATOR_DIAGNOSTIC_MARKER = "Helium: bottom controls coordinator geometry diagnostic."
BOTTOM_CONTROLS_COORDINATOR_LOG_IMPORT = "import android.util.Log;\n"
BOTTOM_CONTROLS_COORDINATOR_CONSTRUCTOR_MARKER = "            Log.i(\n                    \"HeliumBottomControls\",\n                    \"bottom coordinator height=\" + height);\n"
BOTTOM_CONTROLS_COORDINATOR_CONSTRUCTOR_ANCHOR = """        mRootFrameLayout = root;
"""
BOTTOM_CONTROLS_COORDINATOR_DIAGNOSTIC = """        // Helium: bottom controls coordinator geometry diagnostic.
        Log.i(
                "HeliumBottomControls",
                "bottom coordinator height=" + height);
"""
NATIVE_TAB_SCENE_DIAGNOSTIC_ANCHOR = "  gfx::RectF content(0, y_offset, width, height);\n"
NATIVE_TAB_SCENE_DIAGNOSTIC = """  // Helium: native tab scene layer geometry diagnostic.
  LOG(WARNING) << "HeliumTabStripNative y=" << y_offset
               << " width=" << width << " height=" << height
               << " root_bounds=" << layer()->bounds().ToString()
               << " root_hidden=" << layer()->hide_layer_and_subtree()
               << " child_bounds=" << tab_strip_layer_->bounds().ToString();
"""
NATIVE_TAB_SCENE_POSITION_OLD = """  gfx::RectF content(0, y_offset, width, height);
  layer()->SetPosition(gfx::PointF(0, y_offset));
  background_layer_->SetBounds(gfx::Size(width, height));
"""
NATIVE_TAB_SCENE_POSITION_NEW = """  gfx::RectF content(0, y_offset, width, height);
  // Helium: keep the root at the compositor origin; move only the tab layer.
  layer()->SetPosition(gfx::PointF(0, 0));
  background_layer_->SetPosition(gfx::PointF(0, y_offset));
  background_layer_->SetBounds(gfx::Size(width, height));
"""
NATIVE_TAB_SCENE_CONTENT_OLD = """  if (content_tree_) {
    content_tree_->layer()->SetPosition(gfx::PointF(0, -y_offset));
  }
"""
NATIVE_TAB_SCENE_CONTENT_NEW = """  if (content_tree_) {
    content_tree_->layer()->SetPosition(gfx::PointF(0, 0));
  }
"""
SCENE_SCRIM_OLD = """            calculateScrimOpacityDuringHeightTransition(visibleHeightDp);
            mStatusBarColorController.setTabStripColorOverlay(
                    getStripTransitionScrimColor(), mStripTransitionScrimOpacity);
"""
OFFSET_TAG_MARKER = "Helium: bottom tab scene uses absolute coordinates without browser offset tag."
OFFSET_TAG_OLD = """    @Override
    public void updateOffsetTagsInfo(@Nullable BrowserControlsOffsetTagsInfo offsetTagsInfo) {
        // LINT.IfChange(updateOffsetTagsInfo)
        if (offsetTagsInfo != null) {
"""
OFFSET_TAG_NEW = """    @Override
    public void updateOffsetTagsInfo(@Nullable BrowserControlsOffsetTagsInfo offsetTagsInfo) {
        // Helium: bottom tab scene uses absolute coordinates without browser offset tag.
        if (mBrowserControlsStateProvider.getControlsPosition()
                == BrowserControlsStateProvider.ControlsPosition.BOTTOM) {
            mStaticLayoutNeedsOffsetTagSupplier.set(true);
            mTabStripTreeProvider.updateOffsetTag(null);
            return;
        }
        // LINT.IfChange(updateOffsetTagsInfo)
        if (offsetTagsInfo != null) {
"""
SCENE_SCRIM_NEW = """            calculateScrimOpacityDuringHeightTransition(visibleHeightDp);
            if (mBrowserControlsStateProvider.getControlsPosition()
                    == BrowserControlsStateProvider.ControlsPosition.BOTTOM) {
                // Helium: bottom tab scene clears transition scrim every frame.
                mStripTransitionScrimOpacity = 0f;
            }
            mStatusBarColorController.setTabStripColorOverlay(
                    getStripTransitionScrimColor(), mStripTransitionScrimOpacity);
"""
SCENE_PADDING_OLD = """                getActiveStripLayoutHelper().getLeftPaddingToDraw(),
                getActiveStripLayoutHelper().getRightPaddingToDraw(),
                mTopPadding);
"""
SCENE_PADDING_NEW = """                getActiveStripLayoutHelper().getLeftPaddingToDraw(),
                getActiveStripLayoutHelper().getRightPaddingToDraw(),
                getSceneTopPaddingForOldAndroid());
"""
SCENE_PADDING_METHOD = """    // Helium: bottom tab scene uses zero top padding.
    private float getSceneTopPaddingForOldAndroid() {
        boolean bottomToolbar =
                mBrowserControlsStateProvider.getControlsPosition()
                        == BrowserControlsStateProvider.ControlsPosition.BOTTOM;
        float sceneTopPadding = bottomToolbar ? 0 : mTopPadding;
        Log.i(
                "TabStripLayer",
                "scene padding position=%s topPadding=%.1f sceneTopPadding=%.1f height=%.1f",
                bottomToolbar ? "BOTTOM" : "TOP",
                mTopPadding,
                sceneTopPadding,
                getHeight());
        return sceneTopPadding;
    }

"""
STRIP_POSITION_REFRESH_METHOD = """    // Helium: reset bottom tab strip coordinates when returning to top.
    public void onOldAndroidControlsPositionChanged(
            @BrowserControlsStateProvider.ControlsPosition int controlsPosition) {
        boolean bottomToolbar =
                controlsPosition == BrowserControlsStateProvider.ControlsPosition.BOTTOM;
        mIsHeightTransitioning = false;
        mStripTransitionScrimOpacity = 0f;
        mStatusBarColorController.setTabStripColorOverlay(
                android.graphics.Color.TRANSPARENT, mStripTransitionScrimOpacity);
        if (!bottomToolbar) {
            mBottomTabStripYOffsetDp = 0;
            setStripVisibilityState(StripVisibilityState.HIDDEN_BY_HEIGHT_TRANSITION, true);
            setStripVisibilityState(StripVisibilityState.HIDDEN_BY_FADE, true);
            onLayerYOffsetChanged(0, Math.round(mHeight * mDensity));
        } else {
            onSizeChanged(mWidth, mHeight, mLastVisibleViewportOffsetY, mOrientation);
            pushAndUpdateStrip(mSceneLayerYOffset, mSceneLayerVisibleHeight);
        }
        Log.i(
                "TabStripLayer",
                "old-android position refresh position=%s offset=%.1f visibleHeight=%.1f state=%d rect=%.1f,%.1f,%.1f,%.1f",
                bottomToolbar ? "BOTTOM" : "TOP",
                mBottomTabStripYOffsetDp,
                mSceneLayerVisibleHeight,
                getStripVisibilityStateSupplier().get(),
                mStripFilterArea.left,
                mStripFilterArea.top,
                mStripFilterArea.right,
                mStripFilterArea.bottom);
    }

"""
STRIP_MANAGER_NORMALIZED_MARKER = "Helium: normalize bottom tab strip touch routing."
STRIP_EVENT_TOUCH_LOCAL_MARKER = "Helium: dispatch bottom tab strip events in strip-local coordinates."
STRIP_EVENT_TOUCH_LOCAL_METHOD = """                    // Helium: dispatch bottom tab strip events in strip-local coordinates.
                    @Override
                    public boolean onTouchEventInternal(MotionEvent e) {
                        boolean bottomToolbar =
                                mBrowserControlsStateProvider.getControlsPosition()
                                        == BrowserControlsStateProvider.ControlsPosition.BOTTOM;
                        float offsetPx = bottomToolbar ? mBottomTabStripYOffsetDp * mDensity : 0;
                        if (offsetPx == 0) return super.onTouchEventInternal(e);
                        e.offsetLocation(0, -offsetPx);
                        try {
                            return super.onTouchEventInternal(e);
                        } finally {
                            e.offsetLocation(0, offsetPx);
                        }
                    }
"""
STRIP_MANAGER_NORMALIZED_FILTER = """        // Helium: normalize bottom tab strip touch routing.
        mEventFilter =
                new AreaMotionEventFilter(context, mTabStripEventHandler, null, false, false) {
                    @Override
                    protected boolean isMotionEventInArea(MotionEvent e) {
                        boolean bottomToolbar =
                                mBrowserControlsStateProvider.getControlsPosition()
                                        == BrowserControlsStateProvider.ControlsPosition.BOTTOM;
                        boolean inArea =
                                bottomToolbar
                                        && mScrollableStripHeight > 0
                                        ? mStripFilterArea.contains(
                                                e.getX() / mDensity,
                                                e.getY() / mDensity)
                                        : super.isMotionEventInArea(e);
                        if (e.getActionMasked() == MotionEvent.ACTION_DOWN) {
                            Log.i(
                                    "TabStripLayer",
                                    "old-android event down x=%.1f y=%.1f inArea=%b rect=%.1f,%.1f,%.1f,%.1f",
                                    e.getX() / mDensity,
                                    e.getY() / mDensity,
                                    inArea,
                                    mStripFilterArea.left,
                                    mStripFilterArea.top,
                                    mStripFilterArea.right,
                                    mStripFilterArea.bottom);
                        }
                        if (inArea) return true;

                        // Allow right-clicks in empty spaces of the tab strip (e.g., top/side
                        // paddings) to be intercepted by the tab strip to show the context menu.
                        // Regular touch events in these regions should still fall through to the
                        // OS for window dragging.
                        if (e.getButtonState() == MotionEvent.BUTTON_SECONDARY) {
                            float x = e.getX() / mDensity;
                            float y = e.getY() / mDensity;
                            if (x >= 0 && x <= mWidth && y >= 0 && y <= mStripFilterArea.bottom) {
                                return true;
                            }
                        }
                        return false;
                    }

                    @Override
                    public boolean onTouchEventInternal(MotionEvent e) {
                        boolean bottomToolbar =
                                mBrowserControlsStateProvider.getControlsPosition()
                                        == BrowserControlsStateProvider.ControlsPosition.BOTTOM;
                        float offsetPx = bottomToolbar ? mBottomTabStripYOffsetDp * mDensity : 0;
                        if (offsetPx == 0) return super.onTouchEventInternal(e);
                        e.offsetLocation(0, -offsetPx);
                        try {
                            return super.onTouchEventInternal(e);
                        } finally {
                            e.offsetLocation(0, offsetPx);
                        }
                    }
                };

"""
STRIP_EVENT_OFFSET_BOUNDS = """        float eventTop = bottomToolbar ? mBottomTabStripYOffsetDp : 0;
        mStripFilterArea.set(
                mLeftPadding,
                mTopPadding + eventTop,
                mWidth - mRightPadding,
                eventBottom + eventTop);"""
POSITION_CONTROLLER = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/"
    "ToolbarPositionController.java"
)
POSITION_OLD = """        return !isCustomTab
                && !DeviceInfo.isAutomotive()
                && !DeviceFormFactor.isNonMultiDisplayContextOnTablet(context);"""
POSITION_NEW = """        // Helium: desktop mode can use the bottom address bar on old-android.
        return !isCustomTab;"""
POSITION_MARKER = "Helium: desktop mode can use the bottom address bar on old-android."

STRING_ANCHOR = """      <message name="IDS_ADDRESS_BAR_SETTINGS_BOTTOM" desc="Title for the toggle that will show the address bar on the bottom. [CHAR_LIMIT=32]">
        Bottom
      </message>
"""
STRING_NEW = STRING_ANCHOR + """
      <message name="IDS_HIDE_DESKTOP_TAB_STRIP_TITLE" desc="Title for the setting that hides the desktop tab strip.">
        Hide desktop tab bar
      </message>
"""
STRING_MARKER = "IDS_HIDE_DESKTOP_TAB_STRIP_TITLE"


def replace_once(text: str, old: str, new: str, path: Path, marker: str) -> tuple[str, bool]:
    if new in text:
        return text, False
    if marker in text and old not in text:
        return text, False
    if text.count(old) != 1:
        raise SystemExit(f"Expected one patch anchor in {path}: {marker}")
    return text.replace(old, new, 1), True


def normalize_strip_touch_routing(manager_text: str) -> tuple[str, bool]:
    method_with_comment = STRIP_EVENT_TOUCH_LOCAL_METHOD
    method_without_comment = method_with_comment.replace(
        "                    // Helium: dispatch bottom tab strip events in strip-local coordinates.\n",
        "",
        1,
    )
    positions = [
        position
        for method in (method_with_comment, method_without_comment)
        for position in [manager_text.find(method)]
        if position >= 0
    ]
    if not positions:
        return manager_text, False
    insertion = min(positions)
    normalized = manager_text.replace(method_with_comment, "")
    normalized = normalized.replace(method_without_comment, "")
    normalized = normalized[:insertion] + method_with_comment + normalized[insertion:]
    return normalized, normalized != manager_text


def patch_file(root: Path, relative: Path, changes: tuple[tuple[str, str, str], ...]) -> bool:
    path = root / relative
    if not path.is_file():
        raise SystemExit(f"Expected Chromium file not found: {path}")
    text = path.read_text(encoding="utf-8")
    original = text
    for old, new, marker in changes:
        text, _ = replace_once(text, old, new, path, marker)
    if text != original:
        path.write_text(text, encoding="utf-8")
        return True
    return False


def patch_main_settings(root: Path) -> bool:
    path = root / MAIN_SETTINGS
    if not path.is_file():
        raise SystemExit(f"Expected Chromium file not found: {path}")
    text = path.read_text(encoding="utf-8")
    if MAIN_MARKER in text:
        return False
    if MAIN_V158_OLD in text:
        text = text.replace(MAIN_V158_OLD, MAIN_NEW, 1)
    elif MAIN_OLD in text:
        text = text.replace(MAIN_OLD, MAIN_NEW, 1)
    else:
        raise SystemExit(f"Expected one patch anchor in {path}: {MAIN_MARKER}")
    path.write_text(text, encoding="utf-8")
    return True


def patch_bottom_scene_visibility(root: Path) -> bool:
    path = root / BOTTOM_SCENE_LAYER
    if not path.is_file():
        raise SystemExit(f"Expected Chromium file not found: {path}")
    text = path.read_text(encoding="utf-8")
    if BOTTOM_SCENE_VISIBILITY_MARKER in text:
        return False
    if BOTTOM_SCENE_VISIBILITY_LEGACY_MARKER in text:
        old_method_start = text.index("    public boolean isSceneOverlayTreeShowing() {")
        old_method_end = text.index("\n    }", old_method_start) + len("\n    }")
        text = text[:old_method_start] + BOTTOM_SCENE_VISIBILITY_NEW.rstrip() + text[old_method_end:]
        path.write_text(text, encoding="utf-8")
        return True
    if BOTTOM_SCENE_VISIBILITY_OLD not in text:
        raise SystemExit(f"Bottom scene visibility anchor not found in {path}")
    path.write_text(
        text.replace(BOTTOM_SCENE_VISIBILITY_OLD, BOTTOM_SCENE_VISIBILITY_NEW, 1),
        encoding="utf-8",
    )
    return True


def patch_overlay_order(root: Path) -> bool:
    path = root / LAYOUT_MANAGER
    if not path.is_file():
        raise SystemExit(f"Expected Chromium file not found: {path}")
    text = path.read_text(encoding="utf-8")
    marker_line = "                    // Helium: keep the tab strip in front of the toolbar scene on old-android.\n"
    normalized_marker_text = re.sub(
        r"(?m)^[ \t]*// Helium: keep the tab strip in front of the toolbar scene on old-android\.\n(?:[ \t]*// Helium: keep the tab strip in front of the toolbar scene on old-android\.\n)+",
        marker_line,
        text,
    )
    if normalized_marker_text != text:
        text = normalized_marker_text
        path.write_text(text, encoding="utf-8")
        return True
    if OVERLAY_ORDER_NEW in text:
        return False
    if OVERLAY_ORDER_LEGACY in text:
        text = text.replace(OVERLAY_ORDER_LEGACY, OVERLAY_ORDER_NEW, 1)
        path.write_text(text, encoding="utf-8")
        return True
    if OVERLAY_ORDER_OLD in text:
        text = text.replace(OVERLAY_ORDER_OLD, OVERLAY_ORDER_NEW, 1)
        path.write_text(text, encoding="utf-8")
        return True
    # Chromium source variants differ in comments and may contain stale duplicate markers.
    # Always rebuild the affected class run so the final order is deterministic.
    overlay_start = text.find("        overlayOrder =")
    overlay_end = text.find("        for (int i = 0; i < overlayOrder.length;", overlay_start)
    if overlay_start < 0 or overlay_end < 0:
        return False
    overlay_text = text[overlay_start:overlay_end]
    overlay_text = re.sub(
        r"(?m)^\s*// Helium: keep the tab strip in front of the toolbar scene on old-android\.\n",
        "",
        overlay_text,
    )
    text = text[:overlay_start] + overlay_text + text[overlay_end:]
    class_names = (
        "StripLayoutHelperManager.class,",
        "BookmarkBarSceneLayer.class,",
        "ReadAloudMiniPlayerSceneLayer.class,",
        "TopToolbarOverlayCoordinator.class,",
        "ScrollingBottomViewSceneLayer.class,",
    )
    positions = [text.find(name) for name in class_names]
    if all(position >= 0 for position in positions):
        start = min(positions)
        end = max(positions) + len(class_names[-1])
        prefix = text[:start]
        suffix = text[end:]
        replacement = OVERLAY_ORDER_NEW.strip("\n") + "\n"
        normalized = prefix + replacement + suffix
        normalized = normalized.replace(
            "\n\n\n        for (int i = 0; i < overlayOrder.length;",
            "\n\n        for (int i = 0; i < overlayOrder.length;",
            1,
        )
        if normalized == text:
            return False
        path.write_text(normalized, encoding="utf-8")
        return True
    raise SystemExit(f"Scene overlay order anchor not found in {path}")


def patch_bottom_controls_scene_offset(root: Path) -> bool:
    path = root / BOTTOM_CONTROLS_MEDIATOR
    if not path.is_file():
        raise SystemExit(f"Expected Chromium file not found: {path}")
    text = path.read_text(encoding="utf-8")
    for import_line in (BOTTOM_CONTROLS_OFFSET_IMPORT, BOTTOM_CONTROLS_OFFSET_CONTEXT_IMPORT):
        if import_line in text:
            continue
        anchor = "import org.chromium.base.Callback;\n"
        if anchor in text:
            text = text.replace(anchor, anchor + import_line, 1)
        else:
            first_import = text.find("import ")
            if first_import >= 0:
                text = text[:first_import] + import_line + text[first_import:]
            else:
                first_class = text.find("class ")
                if first_class < 0:
                    raise SystemExit(f"BottomControlsMediator import anchor not found in {path}")
                text = text[:first_class] + import_line + "\n" + text[first_class:]
    changed = False
    if BOTTOM_CONTROLS_OFFSET_LEGACY in text:
        text = text.replace(BOTTOM_CONTROLS_OFFSET_LEGACY, BOTTOM_CONTROLS_OFFSET_NEW, 1)
        changed = True
    elif BOTTOM_CONTROLS_OFFSET_MARKER not in text:
        if BOTTOM_CONTROLS_OFFSET_OLD not in text:
            raise SystemExit(f"Bottom controls offset anchor not found in {path}")
        text = text.replace(BOTTOM_CONTROLS_OFFSET_OLD, BOTTOM_CONTROLS_OFFSET_NEW, 1)
        changed = True
    if text != path.read_text(encoding="utf-8"):
        changed = True
    if changed:
        path.write_text(text, encoding="utf-8")
    return changed


def patch_mini_origin_scene_suppression(root: Path) -> bool:
    path = root / MINI_ORIGIN_BAR
    if not path.is_file():
        raise SystemExit(f"Expected Chromium file not found: {path}")
    text = path.read_text(encoding="utf-8")
    changed = False
    if MINI_ORIGIN_SUPPRESSION_MARKER not in text:
        if text.count(MINI_ORIGIN_SUPPRESSION_OLD) < 1:
            raise SystemExit(f"Expected MiniOriginBarController scene suppression anchor in {path}")
        text = text.replace(
            MINI_ORIGIN_SUPPRESSION_OLD,
            MINI_ORIGIN_SUPPRESSION_COMMENT
            + "\n        mSuppressToolbarSceneLayerSupplier.set(true);",
        )
        changed = True
    if MINI_ORIGIN_SUPPRESSION_STATE in text:
        replacement = (
            MINI_ORIGIN_SUPPRESSION_COMMENT
            + "\n            mSuppressToolbarSceneLayerSupplier.set(true);"
        )
        text = text.replace(MINI_ORIGIN_SUPPRESSION_STATE, replacement)
        changed = True
    animation_end_assignment = (
        "            mSuppressToolbarSceneLayerSupplier.set(mShowingMiniOriginBar.getAsBoolean());"
    )
    if animation_end_assignment in text:
        text = text.replace(
            animation_end_assignment,
            MINI_ORIGIN_SUPPRESSION_COMMENT
            + "\n            mSuppressToolbarSceneLayerSupplier.set(true);",
        )
        changed = True
    if MINI_ORIGIN_ANIMATION_SUPPRESSION_STATE in text:
        text = text.replace(
            MINI_ORIGIN_ANIMATION_SUPPRESSION_STATE,
            MINI_ORIGIN_SUPPRESSION_COMMENT
            + "\n            mSuppressToolbarSceneLayerSupplier.set(true);",
        )
        changed = True
    if changed:
        path.write_text(text, encoding="utf-8")
    return changed


def _replace_java_block(text: str, anchor: str, replacement: str, path: Path) -> str:
    start = text.find(anchor)
    if start < 0:
        raise SystemExit(f"Expected Java block anchor not found in {path}: {anchor}")
    opening = text.find("{", start)
    if opening < 0:
        raise SystemExit(f"Expected Java block body not found in {path}: {anchor}")
    depth = 0
    for index in range(opening, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[:start] + replacement + text[index + 1 :]
    raise SystemExit(f"Unclosed Java block in {path}: {anchor}")


def patch_toolbar_container_height(text: str, path: Path) -> str:
    measure_start = text.find("    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {")
    if measure_start < 0:
        measure_replacements = (
            (TOOLBAR_HEIGHT_ON_MEASURE_OLD, TOOLBAR_HEIGHT_ON_MEASURE_NEW),
            (TOOLBAR_HEIGHT_ON_MEASURE_CURRENT, TOOLBAR_HEIGHT_ON_MEASURE_NEW),
            (TOOLBAR_HEIGHT_ON_MEASURE_STALE, TOOLBAR_HEIGHT_ON_MEASURE_NEW),
        )
        for old, new in measure_replacements:
            if old in text:
                text = text.replace(old, new, 1)
                break
        if TOOLBAR_HEIGHT_ON_SIZE_OLD in text:
            text = text.replace(TOOLBAR_HEIGHT_ON_SIZE_OLD, TOOLBAR_HEIGHT_ON_SIZE_NEW, 1)
        return text
    measure_markers = (
        "        // Helium: remeasure tablet bottom toolbar without tab-strip space.\n",
        "        // Helium: remeasure old-android bottom toolbar as one row.\n",
        "        // Helium: keep the Android container aligned with the compositor tab strip.\n",
    )
    measure_marker_start = -1
    measure_marker = measure_markers[0]
    for candidate in measure_markers:
        candidate_start = text.find(candidate, measure_start)
        if candidate_start >= 0:
            measure_marker = candidate
            measure_marker_start = candidate_start
            break
    measure_end_anchor = "        updateToolbarContainerTopMargin();"
    measure_end = text.find(measure_end_anchor, measure_start)
    if measure_marker_start < 0:
        # Chromium M159 moved the top-margin update into the unmodified upstream
        # onMeasure() body. Replace its body prefix after the method signature.
        measure_marker_start = measure_start + len(
            "    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {\n"
        )
    if measure_end < 0:
        raise SystemExit(f"ToolbarControlContainer measure height anchor not found in {path}")
    measure_replacement = """        // Helium: keep the Android container aligned with the compositor tab strip.
        if (mToolbarHairline != null) {
            boolean bottomToolbar =
                    ((CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams()).anchorGravity
                            == Gravity.TOP;
            mutateToolbarLayoutParams().topMargin = bottomToolbar ? 0 : mTabStripHeight;
            setMinimumHeight(
                    mToolbarLayoutHeight
                            + (bottomToolbar ? 0 : mTabStripHeight)
                            + getToolbarHairlineHeight());
        }
"""
    text = text[:measure_marker_start] + measure_replacement + text[measure_end:]

    measure_start = text.find("    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {")
    super_call = "        super.onMeasure(widthMeasureSpec, heightMeasureSpec);\n"
    super_start = text.find(super_call, measure_start)
    debug_anchor = "        if (ChromeFeatureList.sDebugToolbarPositioning.isEnabled()) {"
    debug_start = text.find(debug_anchor, super_start + len(super_call))
    if super_start < 0 or debug_start < 0:
        raise SystemExit(f"ToolbarControlContainer post-measure anchor not found in {path}")
    post_measure = """        // Helium: constrain old-android toolbar measurement to its visible rows.
        if (mToolbarHairline != null) {
            boolean bottomToolbar =
                    ((CoordinatorLayout.LayoutParams) mToolbarHairline.getLayoutParams()).anchorGravity
                            == Gravity.TOP;
            int targetHeight =
                    mToolbarLayoutHeight
                            + (bottomToolbar ? 0 : mTabStripHeight)
                            + getToolbarHairlineHeight();
            setMeasuredDimension(getMeasuredWidth(), targetHeight);
            setMinimumHeight(targetHeight);
        }

"""
    post_markers = (
        "        // Helium: constrain old-android bottom toolbar to one row.\n",
        "        // Helium: constrain old-android toolbar measurement to its visible rows.\n",
    )
    prior_marker = max(
        (text.rfind(marker, super_start, debug_start) for marker in post_markers),
        default=-1,
    )
    if prior_marker >= 0:
        post_end = text.find("\n\n", prior_marker)
        if post_end < 0 or post_end > debug_start:
            raise SystemExit(f"ToolbarControlContainer post-measure block end not found in {path}")
        text = text[:prior_marker] + post_measure.rstrip() + text[post_end:]
    else:
        insert_at = super_start + len(super_call)
        text = text[:insert_at] + post_measure + text[insert_at:]

    size_anchor = "        if (newH != oldH && mHeightChangedSupplier != null) {"
    size_replacement = """        if (newH != oldH && mHeightChangedSupplier != null) {
            boolean bottomToolbar =
                    mToolbarHairline != null
                            && ((CoordinatorLayout.LayoutParams)
                                                    mToolbarHairline.getLayoutParams())
                                            .anchorGravity
                                    == Gravity.TOP;
            int reportedHeight =
                    bottomToolbar
                            ? mToolbarLayoutHeight + getToolbarHairlineHeight()
                            : newH;
            mHeightChangedSupplier.set(reportedHeight);
        }"""
    text = _replace_java_block(text, size_anchor, size_replacement, path)

    transition_start = text.find("    public void onHeightTransitionFinished(boolean success) {")
    if transition_start < 0:
        raise SystemExit(f"ToolbarControlContainer height transition method not found in {path}")
    transition_end = text.find("\n    private @Nullable AppHeaderState", transition_start)
    if transition_end < 0:
        raise SystemExit(f"ToolbarControlContainer height transition end not found in {path}")
    transition = text[transition_start:transition_end]
    variable = "boolean oldAndroidTabletToolbar ="
    expression_start = transition.find(variable)
    if expression_start < 0:
        # Chromium M159 computes the transition minimum height directly instead of
        # keeping the legacy oldAndroidTabletToolbar state variable.
        min_height = """                            int minHeight =
                                    mToolbar.getTabStripHeight()
                                            + getToolbarHeight()
                                            + getToolbarHairlineHeight();
"""
        replacement = min_height + """                            boolean bottomToolbar =
                                    mToolbarHairline != null
                                            && ((CoordinatorLayout.LayoutParams)
                                                                    mToolbarHairline.getLayoutParams())
                                                            .anchorGravity
                                                    == Gravity.TOP;
                            if (bottomToolbar) {
                                minHeight = mToolbarLayoutHeight + getToolbarHairlineHeight();
                            }
"""
        if min_height not in transition:
            raise SystemExit(f"ToolbarControlContainer transition height state not found in {path}")
        transition = transition.replace(min_height, replacement, 1)
    else:
        expression_end = transition.find(";", expression_start)
        if expression_end < 0:
            raise SystemExit(f"ToolbarControlContainer transition height state is incomplete in {path}")
        normalized_expression = """boolean oldAndroidTabletToolbar =
                                        mToolbarHairline != null
                                                && ((CoordinatorLayout.LayoutParams)
                                                                        mToolbarHairline
                                                                                .getLayoutParams())
                                                                .anchorGravity
                                                        == Gravity.TOP"""
        transition = (
            transition[:expression_start]
            + normalized_expression
            + transition[expression_end:]
        )
    duplicate_block = """                            boolean bottomToolbar =
                                    mToolbarHairline != null
                                            && ((CoordinatorLayout.LayoutParams)
                                                                    mToolbarHairline.getLayoutParams())
                                                            .anchorGravity
                                                    == Gravity.TOP;
                            if (bottomToolbar) {
                                minHeight = mToolbarLayoutHeight + getToolbarHairlineHeight();
                            }
"""
    first = transition.find(duplicate_block)
    while first >= 0:
        duplicate = transition.find(duplicate_block, first + len(duplicate_block))
        if duplicate < 0:
            break
        transition = transition[:duplicate] + transition[duplicate + len(duplicate_block):]

    text = text[:transition_start] + transition + text[transition_end:]
    return text


def patch_source(root: Path) -> bool:
    changed = False
    manager_path = root / TOOLBAR_MANAGER
    manager_text = manager_path.read_text(encoding="utf-8")
    if MANAGER_INSET_REFRESH_MARKER not in manager_text:
        manager_text = manager_text.replace(
            '        if ("hide_desktop_tab_strip".equals(key)) {\n            syncOldAndroidTabStripState(null);\n        }',
            '        if ("hide_desktop_tab_strip".equals(key)) {\n'
            '            // Helium: restore the web content viewport when the tab strip is hidden.\n'
            '            updateBottomToolbarApplicationInset();\n'
            '            syncOldAndroidTabStripState(null);\n'
            '        }',
            1,
        )
        if MANAGER_INSET_REFRESH_MARKER in manager_text:
            manager_path.write_text(manager_text, encoding="utf-8")
            changed = True
    if BOTTOM_APP_BAR_HEIGHT_MARKER not in manager_text:
        if BOTTOM_APP_BAR_HEIGHT_LEGACY in manager_text:
            manager_text = manager_text.replace(
                BOTTOM_APP_BAR_HEIGHT_LEGACY, BOTTOM_APP_BAR_HEIGHT_NEW, 1
            )
            manager_path.write_text(manager_text, encoding="utf-8")
            changed = True
        elif BOTTOM_APP_BAR_HEIGHT_OLD in manager_text:
            manager_text = manager_text.replace(
                BOTTOM_APP_BAR_HEIGHT_OLD, BOTTOM_APP_BAR_HEIGHT_NEW, 1
            )
            manager_path.write_text(manager_text, encoding="utf-8")
            changed = True
    changed |= patch_bottom_scene_visibility(root)
    changed |= patch_overlay_order(root)
    changed |= patch_bottom_controls_scene_offset(root)
    binder_path = root / BOTTOM_CONTROLS_BINDER
    if binder_path.is_file():
        binder_text = binder_path.read_text(encoding="utf-8")
        if "import org.chromium.base.Log;\n" not in binder_text:
            import_anchor = "import org.chromium.ui.modelutil.PropertyKey;\n"
            if import_anchor in binder_text:
                binder_text = binder_text.replace(
                    import_anchor,
                    "import org.chromium.base.Log;\n" + import_anchor,
                    1,
                )
                changed = True
            else:
                first_import = binder_text.find("import ")
                if first_import < 0:
                    raise SystemExit(f"BottomControlsViewBinder import anchor not found in {binder_path}")
                binder_text = (
                    binder_text[:first_import]
                    + "import org.chromium.base.Log;\n"
                    + binder_text[first_import:]
                )
                changed = True
        if BOTTOM_CONTROLS_BINDER_METHOD_MARKER not in binder_text:
            import_anchor = "import org.chromium.build.annotations.NullMarked;\n"
            if BOTTOM_CONTROLS_BINDER_LOG_IMPORT not in binder_text:
                if import_anchor not in binder_text:
                    raise SystemExit(
                        f"BottomControlsViewBinder annotation import anchor not found in {binder_path}"
                    )
                binder_text = binder_text.replace(
                    import_anchor,
                    BOTTOM_CONTROLS_BINDER_LOG_IMPORT + import_anchor,
                    1,
                )
            method_anchor = "    static void bind("
            if method_anchor not in binder_text:
                raise SystemExit(f"BottomControlsViewBinder bind method anchor not found in {binder_path}")
            binder_text = binder_text.replace(
                method_anchor,
                "    @DoNotStripLogs\n" + method_anchor,
                1,
            )
            changed = True
        if BOTTOM_CONTROLS_BINDER_DIAGNOSTIC_MARKER not in binder_text and BOTTOM_CONTROLS_BINDER_ANCHOR in binder_text:
            binder_text = binder_text.replace(
                BOTTOM_CONTROLS_BINDER_ANCHOR,
                BOTTOM_CONTROLS_BINDER_DIAGNOSTIC + BOTTOM_CONTROLS_BINDER_ANCHOR,
                1,
            )
            changed = True
        if changed:
            binder_path.write_text(binder_text, encoding="utf-8")
    coordinator_path = root / BOTTOM_CONTROLS_COORDINATOR
    if coordinator_path.is_file():
        coordinator_text = coordinator_path.read_text(encoding="utf-8")
        if BOTTOM_CONTROLS_COORDINATOR_LOG_IMPORT not in coordinator_text:
            import_anchor = "import android.view.View;\n"
            if import_anchor not in coordinator_text:
                raise SystemExit(
                    f"BottomControlsCoordinator import anchor not found in {coordinator_path}"
                )
            coordinator_text = coordinator_text.replace(
                import_anchor,
                import_anchor + BOTTOM_CONTROLS_COORDINATOR_LOG_IMPORT,
                1,
            )
            changed = True
        if (
            BOTTOM_CONTROLS_COORDINATOR_DIAGNOSTIC_MARKER not in coordinator_text
            and BOTTOM_CONTROLS_COORDINATOR_CONSTRUCTOR_ANCHOR in coordinator_text
        ):
            coordinator_text = coordinator_text.replace(
                BOTTOM_CONTROLS_COORDINATOR_CONSTRUCTOR_ANCHOR,
                BOTTOM_CONTROLS_COORDINATOR_DIAGNOSTIC
                + BOTTOM_CONTROLS_COORDINATOR_CONSTRUCTOR_ANCHOR,
                1,
            )
            changed = True
        if changed:
            coordinator_path.write_text(coordinator_text, encoding="utf-8")
    native_scene_path = root / Path("chrome/browser/android/compositor/scene_layer/tab_strip_scene_layer.cc")
    if not native_scene_path.is_file():
        native_scene_text = None
    else:
        native_scene_text = native_scene_path.read_text(encoding="utf-8")
    if native_scene_text is not None and NATIVE_TAB_SCENE_DIAGNOSTIC_MARKER not in native_scene_text:
        if NATIVE_TAB_SCENE_DIAGNOSTIC_ANCHOR not in native_scene_text:
            raise SystemExit(f"Native tab scene geometry anchor not found in {native_scene_path}")
        native_scene_text = native_scene_text.replace(
            NATIVE_TAB_SCENE_DIAGNOSTIC_ANCHOR,
            NATIVE_TAB_SCENE_DIAGNOSTIC + NATIVE_TAB_SCENE_DIAGNOSTIC_ANCHOR,
            1,
        )
        changed = True
    if native_scene_text is not None and NATIVE_TAB_SCENE_POSITION_OLD in native_scene_text:
        native_scene_text = native_scene_text.replace(
            NATIVE_TAB_SCENE_POSITION_OLD, NATIVE_TAB_SCENE_POSITION_NEW, 1
        )
        changed = True
    if native_scene_text is not None and NATIVE_TAB_SCENE_CONTENT_OLD in native_scene_text:
        native_scene_text = native_scene_text.replace(
            NATIVE_TAB_SCENE_CONTENT_OLD, NATIVE_TAB_SCENE_CONTENT_NEW, 1
        )
        changed = True
    if native_scene_text is not None and changed:
        native_scene_path.write_text(native_scene_text, encoding="utf-8")
    changed |= patch_mini_origin_scene_suppression(root)
    changed |= patch_main_settings(root)
    fragment_path = root / ADDRESS_BAR_FRAGMENT
    fragment_text = fragment_path.read_text(encoding="utf-8")
    fragment_changed = False
    if "import org.chromium.base.ContextUtils;" not in fragment_text:
        base_import = "import org.chromium.base.DeviceInfo;\n"
        if base_import not in fragment_text:
            raise SystemExit(f"Expected address bar settings import anchor in {fragment_path}")
        fragment_text = fragment_text.replace(
            base_import, "import org.chromium.base.ContextUtils;\n" + base_import, 1
        )
        fragment_changed = True
    if "import androidx.preference.Preference;" not in fragment_text:
        if FRAGMENT_IMPORT_OLD in fragment_text:
            fragment_text = fragment_text.replace(FRAGMENT_IMPORT_OLD, FRAGMENT_IMPORT_NEW, 1)
        else:
            base_import = "import org.chromium.base.DeviceInfo;\n"
            if base_import not in fragment_text:
                raise SystemExit(
                    f"Expected address bar settings import anchor in {fragment_path}"
                )
            fragment_text = fragment_text.replace(
                base_import,
                "import androidx.preference.Preference;\n\n" + base_import,
                1,
            )
        fragment_changed = True
    if FRAGMENT_UPDATE_METHOD not in fragment_text:
        if FRAGMENT_UPDATE_METHOD_STORAGE_OLD in fragment_text:
            fragment_text = fragment_text.replace(
                FRAGMENT_UPDATE_METHOD_STORAGE_OLD, FRAGMENT_UPDATE_METHOD, 1
            )
            fragment_changed = True
        elif FRAGMENT_UPDATE_METHOD_LEGACY in fragment_text:
            fragment_text = fragment_text.replace(
                FRAGMENT_UPDATE_METHOD_LEGACY, FRAGMENT_UPDATE_METHOD, 1
            )
            fragment_changed = True
    if FRAGMENT_MARKER not in fragment_text:
        if FRAGMENT_METHOD_OLD in fragment_text:
            fragment_text = fragment_text.replace(FRAGMENT_METHOD_OLD, FRAGMENT_METHOD_NEW, 1)
            fragment_changed = True
        else:
            modern_call = "        overrideDescriptionIfFoldable();\n"
            if fragment_text.count(modern_call) < 1:
                raise SystemExit(f"Expected address bar settings call anchor in {fragment_path}")
            fragment_text = fragment_text.replace(
                modern_call,
                modern_call + "        updateHideDesktopTabsPreference();\n",
                1,
            )
            fragment_changed = True
    if FRAGMENT_UPDATE_METHOD_LEGACY in fragment_text:
        fragment_text = fragment_text.replace(
            FRAGMENT_UPDATE_METHOD_LEGACY, FRAGMENT_UPDATE_METHOD, 1
        )
        fragment_changed = True
    if FRAGMENT_MARKER not in fragment_text:
        fragment_text, updated = replace_once(
            fragment_text,
            FRAGMENT_UPDATE_ANCHOR,
            FRAGMENT_UPDATE_METHOD + FRAGMENT_UPDATE_ANCHOR,
            fragment_path,
            FRAGMENT_MARKER,
        )
        fragment_changed |= updated
    if fragment_changed:
        fragment_path.write_text(fragment_text, encoding="utf-8")
        changed = True
    changed |= patch_file(root, ADDRESS_BAR_XML, ((XML_ANCHOR, XML_NEW, XML_MARKER),))
    changed |= patch_file(
        root,
        ADDRESS_BAR_PREFERENCE,
        (
            (ADDRESS_BAR_SET_OLD, ADDRESS_BAR_SET_NEW, ADDRESS_BAR_SET_MARKER),
            (ADDRESS_BAR_SET_LEGACY, ADDRESS_BAR_SET_NEW, ADDRESS_BAR_SET_MARKER),
        ),
    )
    manager_path = root / TOOLBAR_MANAGER
    manager_text = manager_path.read_text(encoding="utf-8")
    legacy_layout_log = '''                Log.i(
                "HeliumTabLayout",
                "Helium: diagnose old-android tab strip layout state. hide=%b bottom=%b suppress=%b target=%d "
                        + "toolbarHeight=%d topLayer=%d topControls=%d bottomControls=%d "
                        + "container=%d,%d..%d,%d visibility=%d",
                hideTabStrip,
                toolbarAtBottom,
                suppressTabStrip,
                targetHeight,
                mToolbarLayout.getToolbarHeight(),
                mTabStripTopControlLayer.get(),
                mTopControlsStacker.getHeightFromLayerToTop(TopControlType.TOOLBAR),
                mBrowserControlsSizer.getBottomControlsHeight(),
                mControlContainer.getView().getLeft(),
                mControlContainer.getView().getTop(),
                mControlContainer.getView().getRight(),
                mControlContainer.getView().getBottom(),
                mControlContainer.getView().getVisibility());'''
    if legacy_layout_log in manager_text:
        manager_text = manager_text.replace(legacy_layout_log, MANAGER_LAYOUT_DIAGNOSTIC.rstrip(), 1)
        manager_path.write_text(manager_text, encoding="utf-8")
        changed = True
    if "import org.chromium.base.Log;\n" not in manager_text:
        manager_text = manager_text.replace(
            "import org.chromium.base.ContextUtils;\n",
            "import org.chromium.base.ContextUtils;\nimport org.chromium.base.Log;\n",
            1,
        )
        manager_path.write_text(manager_text, encoding="utf-8")
        changed = True
    if MANAGER_NATIVE_INIT_NEW not in manager_text and MANAGER_NATIVE_INIT_OLD in manager_text:
        manager_text = manager_text.replace(MANAGER_NATIVE_INIT_OLD, MANAGER_NATIVE_INIT_NEW, 1)
        manager_path.write_text(manager_text, encoding="utf-8")
        changed = True
    if MANAGER_POSITION_OBSERVER_NEW not in manager_text and MANAGER_POSITION_OBSERVER_OLD in manager_text:
        manager_text = manager_text.replace(MANAGER_POSITION_OBSERVER_OLD, MANAGER_POSITION_OBSERVER_NEW, 1)
        changed = True
    if MANAGER_POSITION_OBSERVER_NEW in manager_text:
        duplicate_inset_callback = """
                    @Override
                    public void onControlsPositionChanged(@ControlsPosition int controlsPosition) {
                        updateBottomToolbarApplicationInset();
                    }
"""
        if duplicate_inset_callback in manager_text:
            manager_text = manager_text.replace(duplicate_inset_callback, "", 1)
            manager_text = manager_text.replace(
                "                        syncOldAndroidTabStripState(controlsPosition);\n",
                "                        syncOldAndroidTabStripState(controlsPosition);\n"
                "                        updateBottomToolbarApplicationInset();\n",
                1,
            )
            changed = True
        manager_path.write_text(manager_text, encoding="utf-8")
    coordinator_path = root / TAB_STRIP_COORDINATOR
    coordinator_text = coordinator_path.read_text(encoding="utf-8")
    if TAB_STRIP_FORCE_MARKER not in coordinator_text:
        coordinator_text = coordinator_text.replace(TAB_STRIP_FORCE_OLD, TAB_STRIP_FORCE_NEW, 1)
        coordinator_path.write_text(coordinator_text, encoding="utf-8")
        changed = True
    height_path = root / TAB_STRIP_HEIGHT_PATH
    height_text = height_path.read_text(encoding="utf-8")
    if "import org.chromium.base.Log;\n" not in height_text:
        import_anchor = "import android.view.View;\n"
        if import_anchor in height_text:
            height_text = height_text.replace(
                import_anchor,
                import_anchor + "import org.chromium.base.Log;\n",
                1,
            )
            height_path.write_text(height_text, encoding="utf-8")
            changed = True
    if "mForceFadeInStrip = true;" in height_text:
        height_text = height_text.replace("        mForceFadeInStrip = true;\n", "", 1)
        height_path.write_text(height_text, encoding="utf-8")
        changed = True
    if TAB_STRIP_FORCE_MARKER in coordinator_text and "forceVisibilityRefresh()" not in height_text:
        height_text = height_text.replace(TAB_STRIP_HEIGHT_FORCE_OLD, TAB_STRIP_HEIGHT_FORCE_NEW, 1)
        height_path.write_text(height_text, encoding="utf-8")
        changed = True
    if TAB_STRIP_SIZE_GUARD_MARKER not in height_text:
        if TAB_STRIP_SIZE_GUARD_OLD not in height_text:
            raise SystemExit(f"Tab strip size guard anchor not found in {height_path}")
        height_text = height_text.replace(TAB_STRIP_SIZE_GUARD_OLD, TAB_STRIP_SIZE_GUARD_NEW, 1)
        height_path.write_text(height_text, encoding="utf-8")
        changed = True
    if TAB_STRIP_HEIGHT_FORCE_MARKER not in height_text:
        if TAB_STRIP_HEIGHT_FORCE_OLD not in height_text:
            raise SystemExit(f"Height transition refresh anchor not found in {height_path}")
        height_text = height_text.replace(TAB_STRIP_HEIGHT_FORCE_OLD, TAB_STRIP_HEIGHT_FORCE_NEW, 1)
        height_path.write_text(height_text, encoding="utf-8")
        changed = True
    manager_upgrade_path = root / TOOLBAR_MANAGER
    manager_upgrade_text = manager_upgrade_path.read_text(encoding="utf-8")
    manager_changed = False
    strip_upgrade_path = root / STRIP_MANAGER
    strip_upgrade_text = strip_upgrade_path.read_text(encoding="utf-8")
    strip_changed = False
    if STRIP_MANAGER_NORMALIZED_MARKER not in strip_upgrade_text:
        filter_pattern = (
            r"(?ms)^        mEventFilter =\n"
            r"                new AreaMotionEventFilter\(context, mTabStripEventHandler, null, false, false\) \{.*?"
            r"^                \};\n\n        mIsHeaderCustomizationSupported ="
        )
        normalized_filter = STRIP_MANAGER_NORMALIZED_FILTER + "        mIsHeaderCustomizationSupported ="
        strip_upgrade_text, filter_count = re.subn(
            filter_pattern, normalized_filter, strip_upgrade_text, count=1
        )
        if filter_count:
            strip_changed = True
    if "    private float mBottomTabStripWindowTopDp;\n" in strip_upgrade_text:
        strip_upgrade_text = strip_upgrade_text.replace(
            "    private float mBottomTabStripWindowTopDp;\n", "", 1
        )
        strip_changed = True
    duplicate_position_update = """        mBottomTabStripYOffsetDp = yOffsetDp;
        int[] location = new int[2];
        mControlContainer.getLocationOnScreen(location);
        mBottomTabStripWindowTopDp = location[1] / mDensity;
        onSizeChanged(mWidth, mHeight, mLastVisibleViewportOffsetY, mOrientation);
"""
    if duplicate_position_update in strip_upgrade_text:
        strip_upgrade_text = strip_upgrade_text.replace(duplicate_position_update, "", 1)
        strip_changed = True
    if STRIP_EVENT_TOUCH_LOCAL_MARKER not in strip_upgrade_text:
        method_anchor = "                    }\n                };\n\n        mIsHeaderCustomizationSupported ="
        if method_anchor in strip_upgrade_text:
            strip_upgrade_text = strip_upgrade_text.replace(
                method_anchor,
                "                    }\n\n"
                + STRIP_EVENT_TOUCH_LOCAL_METHOD
                + "                };\n\n        mIsHeaderCustomizationSupported =",
                1,
            )
            strip_changed = True
    if strip_changed:
        strip_upgrade_path.write_text(strip_upgrade_text, encoding="utf-8")
    if MANAGER_SUPPRESS_COORDINATOR_OLD in manager_upgrade_text:
        manager_upgrade_text = manager_upgrade_text.replace(
            MANAGER_SUPPRESS_COORDINATOR_OLD, MANAGER_SUPPRESS_COORDINATOR_NEW, 1
        )
        manager_changed = True
    if "suppressTabStripAtStart || shouldHideDesktopTabStrip()" in manager_upgrade_text:
        manager_upgrade_text = manager_upgrade_text.replace(
            "suppressTabStripAtStart || shouldHideDesktopTabStrip()",
            "shouldHideDesktopTabStrip()",
        )
        manager_changed = True
    position_callback = re.compile(
        r"(public void onControlsPositionChanged\(@ControlsPosition int controlsPosition\) \{"
        r"[\s\S]*?syncOldAndroidTabStripState\()([^)]*)(\);)"
    )
    manager_upgrade_text, callback_count = position_callback.subn(
        lambda match: match.group(1) + "controlsPosition" + match.group(3)
        if match.group(2) != "controlsPosition"
        else match.group(0),
        manager_upgrade_text,
        count=1,
    )
    if callback_count and manager_upgrade_text != manager_upgrade_path.read_text(encoding="utf-8"):
        manager_changed = True
    if manager_changed:
        manager_upgrade_path.write_text(manager_upgrade_text, encoding="utf-8")
    changed |= manager_changed
    changed |= patch_file(
        root,
        TOOLBAR_MANAGER,
        (
            (MANAGER_IMPORT_OLD, MANAGER_IMPORT_NEW, "import android.content.SharedPreferences.OnSharedPreferenceChangeListener;"),
            (MANAGER_CLASS_OLD, MANAGER_CLASS_NEW, "OnSharedPreferenceChangeListener {"),
            (MANAGER_INITIAL_HEIGHT_OLD, MANAGER_INITIAL_HEIGHT_NEW, "shouldHideDesktopTabStrip()"),
            (MANAGER_INIT_ANCHOR, MANAGER_INIT_NEW, f'registerOnSharedPreferenceChangeListener(this);'),
            (MANAGER_NATIVE_ANCHOR, MANAGER_NATIVE_NEW, "shouldHideDesktopTabStrip() ? 0 : mToolbar.getTabStripHeight()"),
            (MANAGER_DESTROY_ANCHOR, MANAGER_DESTROY_NEW, "unregisterOnSharedPreferenceChangeListener(this)"),
            (MANAGER_METHOD_ANCHOR, MANAGER_METHODS + MANAGER_METHOD_ANCHOR, MANAGER_MARKER),
        ),
    )
    manager_path = root / TOOLBAR_MANAGER
    manager_text = manager_path.read_text(encoding="utf-8")
    if MANAGER_SCENE_SUPPRESSION_MARKER not in manager_text:
        if MANAGER_SCENE_SUPPRESSION_OLD in manager_text:
            manager_text = manager_text.replace(
                MANAGER_SCENE_SUPPRESSION_OLD, MANAGER_SCENE_SUPPRESSION_NEW, 1
            )
            manager_path.write_text(manager_text, encoding="utf-8")
            changed = True
        elif MANAGER_SCENE_SUPPRESSION_LEGACY in manager_text:
            manager_text = manager_text.replace(
                MANAGER_SCENE_SUPPRESSION_LEGACY, MANAGER_SCENE_SUPPRESSION_NEW, 1
            )
            manager_path.write_text(manager_text, encoding="utf-8")
            changed = True
    layer_path = root / TABSTRIP_LAYER
    layer_text = layer_path.read_text(encoding="utf-8")
    if (
        "public int getTopControlVisibility()" in layer_text
        and "public void updateOffsetTag" not in layer_text
    ):
        import subprocess
        git_dir = subprocess.run(
            ["git", "rev-parse", "--git-dir"],
            cwd=root,
            check=False,
            capture_output=True,
            text=True,
        )
        if git_dir.returncode == 0:
            subprocess.run(
                ["git", "checkout", "--", str(TABSTRIP_LAYER)],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            )
            layer_text = layer_path.read_text(encoding="utf-8")
            changed = True
    if TABSTRIP_BOTTOM_COORDINATE_OLD in layer_text:
        layer_text = layer_text.replace(
            TABSTRIP_BOTTOM_COORDINATE_OLD, TABSTRIP_BOTTOM_COORDINATE_NEW, 1
        )
        changed = True
    if TABSTRIP_BOTTOM_MARKER not in layer_text:
        if TABSTRIP_BOTTOM_OLD not in layer_text:
            raise SystemExit(f"Tab strip layer anchor not found in {layer_path}")
        if TABSTRIP_TOP_HEIGHT_MARKER not in layer_text:
            if TABSTRIP_TOP_HEIGHT_OLD not in layer_text:
                raise SystemExit(f"Tab strip top height anchor not found in {layer_path}")
            layer_text = layer_text.replace(
                TABSTRIP_TOP_HEIGHT_OLD, TABSTRIP_TOP_HEIGHT_NEW, 1
            )
            changed = True
        if TABSTRIP_VISIBILITY_MARKER not in layer_text:
            if TABSTRIP_VISIBILITY_OLD not in layer_text:
                raise SystemExit(f"Tab strip visibility anchor not found in {layer_path}")
            layer_text = layer_text.replace(
                TABSTRIP_VISIBILITY_OLD, TABSTRIP_VISIBILITY_NEW, 1
            )
            changed = True
        if "BrowserControlsStateProvider.ControlsPosition" not in layer_text:
            import_anchor = "import org.chromium.chrome.browser.browser_controls.BrowserControlsStateProvider;\n"
            if import_anchor in layer_text:
                layer_text = layer_text.replace(
                    import_anchor,
                    import_anchor + "import org.chromium.chrome.browser.browser_controls.BrowserControlsStateProvider.ControlsPosition;\n",
                    1,
                )
        layer_text = layer_text.replace(
            TABSTRIP_BOTTOM_OLD,
            "        // " + TABSTRIP_BOTTOM_MARKER + "\n" + TABSTRIP_BOTTOM_NEW,
            1,
        )
        layer_path.write_text(layer_text, encoding="utf-8")
        changed = True
    layer_text = layer_path.read_text(encoding="utf-8")
    if TABSTRIP_BOTTOM_MARKER in layer_text:
        if TABSTRIP_BOTTOM_PREVIOUS in layer_text:
            layer_text = layer_text.replace(TABSTRIP_BOTTOM_PREVIOUS, TABSTRIP_BOTTOM_NEW, 1)
            changed = True
        elif TABSTRIP_BOTTOM_PREVIOUS_COMPACT in layer_text:
            layer_text = layer_text.replace(
                TABSTRIP_BOTTOM_PREVIOUS_COMPACT, TABSTRIP_BOTTOM_NEW, 1
            )
            changed = True
        legacy_bottom_formula = """            yOffset =
                    mControlContainer.getView().getRootView().getHeight()
                            - mBrowserControls.getBottomControlsHeight()
                            - mBrowserControls.getBottomControlOffset()
                            - effectiveHeight;
"""
        if legacy_bottom_formula in layer_text:
            layer_text = layer_text.replace(
                legacy_bottom_formula,
                """            int[] controlLocation = new int[2];
            int[] rootLocation = new int[2];
            mControlContainer.getView().getLocationOnScreen(controlLocation);
            mControlContainer.getView().getRootView().getLocationOnScreen(rootLocation);
            yOffset = controlLocation[1] - rootLocation[1] - effectiveHeight;
""",
                1,
            )
            changed = True
        legacy_top_bottom = """        if (mBrowserControls.getControlsPosition() == ControlsPosition.BOTTOM) {
            // Helium: keep the visible tab strip at the top when the address bar is bottom-anchored.
            effectiveHeight = mSupplier.get();
            yOffset = mBrowserControls.getTopControlOffset();
        }
        Log.i(
                TAG,
                "old-android tab layer position=%s height=%d yOffset=%d topOffset=%d bottomHeight=%d bottomOffset=%d",
                mBrowserControls.getControlsPosition() == ControlsPosition.BOTTOM ? "BOTTOM" : "TOP",
                effectiveHeight,
                yOffset,
                mBrowserControls.getTopControlOffset(),
                mBrowserControls.getBottomControlsHeight(),
                mBrowserControls.getBottomControlOffset());
"""
        if legacy_top_bottom in layer_text:
            layer_text = layer_text.replace(
                legacy_top_bottom,
                TABSTRIP_BOTTOM_NEW[len(TABSTRIP_BOTTOM_OLD):],
                1,
            )
            changed = True
    height_start = layer_text.find("    public int getTopControlHeight() {\n")
    visibility_start = layer_text.find("    public int getTopControlVisibility() {\n")
    offset_tag_start = layer_text.find(
        "    @Override\n    public void updateOffsetTag", visibility_start
    )
    if height_start >= 0 and visibility_start > height_start:
        height_end = visibility_start
        normalized_layer = layer_text[:height_start] + TABSTRIP_TOP_HEIGHT_NEW + layer_text[height_end:]
        if normalized_layer != layer_text:
            layer_text = normalized_layer
            changed = True
    visibility_start = layer_text.find("    public int getTopControlVisibility() {\n")
    offset_tag_start = layer_text.find(
        "    @Override\n    public void updateOffsetTag", visibility_start
    )
    if visibility_start >= 0 and offset_tag_start > visibility_start:
        visibility_method = TABSTRIP_VISIBILITY_NEW + "\n"
        normalized_layer = layer_text[:visibility_start] + visibility_method + layer_text[offset_tag_start:]
        if normalized_layer != layer_text:
            layer_text = normalized_layer
            changed = True
    if changed:
        layer_path.write_text(layer_text, encoding="utf-8")
    changed |= patch_position_views(root)
    scene_path = root / TABSTRIP_SCENE_LAYER
    scene_text = scene_path.read_text(encoding="utf-8")
    scene_marker = "Helium: log tab strip scene frame state."
    geometry_marker = "Helium: log bottom tab item geometry."
    old_geometry_log = """            // Helium: log bottom tab item geometry.
            if (i == 0 && yOffset > 0) {
                org.chromium.base.Log.i("TabStripLayer",
                        "bottom tab geometry id=" + st.getTabId()
                                + " x=" + st.getDrawX()
                                + " y=" + st.getDrawY()
                                + " width=" + st.getWidth()
                                + " height=" + st.getHeight()
                                + " topPadding=" + topPaddingDp);
            }
"""
    current_geometry_log = """            // Helium: log bottom tab item geometry.
            if (i == 0 || st.getTabId() == selectedTabId) {
                org.chromium.base.Log.i("TabStripLayer",
                        "tab geometry id=" + st.getTabId()
                                + " selected=" + (st.getTabId() == selectedTabId)
                                + " x=" + st.getDrawX()
                                + " y=" + st.getDrawY()
                                + " width=" + st.getWidth()
                                + " height=" + st.getHeight()
                                + " opacity=" + st.getContainerOpacity()
                                + " activated=" + st.shouldBeVisible()
                                + " shouldVisible=" + st.shouldBeVisible()
                                + " layoutHeight=" + layoutHelper.getHeight());
            }
"""
    enriched_geometry_log = """            // Helium: log bottom tab item geometry.
            if (i == 0) {
                org.chromium.base.Log.i("TabStripLayer",
                        "tab geometry id=" + st.getTabId()
                                + " x=" + st.getDrawX()
                                + " y=" + st.getDrawY()
                                + " width=" + st.getWidth()
                                + " height=" + st.getHeight()
                                + " opacity=" + st.getContainerOpacity()
                                + " activated=" + st.getIsActivated()
                                + " shouldVisible=" + st.shouldBeVisible()
                                + " layoutHeight=" + layoutHelper.getHeight());
            }
"""
    if old_geometry_log in scene_text:
        scene_text = scene_text.replace(old_geometry_log, "", 1)
        scene_path.write_text(scene_text, encoding="utf-8")
        changed = True
    if current_geometry_log in scene_text:
        scene_text = scene_text.replace(current_geometry_log, enriched_geometry_log, 1)
        scene_path.write_text(scene_text, encoding="utf-8")
        changed = True
    if geometry_marker not in scene_text:
        tabs_anchor = "            final StripLayoutTab st = stripTabs[i];\n"
        tabs_log = (
            tabs_anchor
            + "            // Helium: log bottom tab item geometry.\n"
            + "            if (i == 0) {\n"
            + "                org.chromium.base.Log.i(\"TabStripLayer\",\n"
            + "                        \"tab geometry id=\" + st.getTabId()\n"
            + "                                + \" x=\" + st.getDrawX()\n"
            + "                                + \" y=\" + st.getDrawY()\n"
            + "                                + \" width=\" + st.getWidth()\n"
            + "                                + \" height=\" + st.getHeight()\n"
            + "                                + \" opacity=\" + st.getContainerOpacity()\n"
            + "                                + \" activated=\" + st.getIsActivated()\n"
            + "                                + \" shouldVisible=\" + st.shouldBeVisible()\n"
            + "                                + \" layoutHeight=\" + layoutHelper.getHeight());\n"
            + "            }\n"
        )
        if tabs_anchor not in scene_text:
            raise SystemExit(f"Tab strip geometry logging anchor not found in {scene_path}")
        scene_text = scene_text.replace(tabs_anchor, tabs_log, 1)
        scene_path.write_text(scene_text, encoding="utf-8")
        changed = True
    scene_visibility_marker = "Helium: hide the native tab strip scene with the desktop tab setting."
    if scene_visibility_marker not in scene_text:
        scene_anchor = "        final boolean visible = yOffset > -layoutHelper.getHeight();\n"
        scene_replacement = (
            "        // Helium: hide the native tab strip scene with the desktop tab setting.\n"
            "        boolean hideTabStrip = org.chromium.base.ContextUtils.getAppSharedPreferences()\n"
            "                .getBoolean(\"hide_desktop_tab_strip\", false);\n"
            "        final boolean visible = !hideTabStrip && yOffset > -layoutHelper.getHeight();\n"
        )
        if scene_anchor not in scene_text:
            raise SystemExit(f"Tab strip scene visibility anchor not found in {scene_path}")
        scene_text = scene_text.replace(scene_anchor, scene_replacement, 1)
        scene_path.write_text(scene_text, encoding="utf-8")
        changed = True
    if scene_marker not in scene_text:
        scene_anchor = "        final boolean visible = !hideTabStrip && yOffset > -layoutHelper.getHeight();\n"
        scene_log = (
            scene_anchor
            + "        // Helium: log tab strip scene frame state.\n"
            + "        org.chromium.base.Log.i(\"TabStripLayer\",\n"
            + "                \"scene visible=\" + visible + \" hide=\" + hideTabStrip + \" yOffset=\" + yOffset\n"
            + "                        + \" layoutHeight=\" + layoutHelper.getHeight()\n"
            + "                        + \" tabs=\" + stripLayoutTabsToRender.length\n"
            + "                        + \" selected=\" + selectedTabId);\n"
        )
        if scene_anchor not in scene_text:
            raise SystemExit(f"Tab strip scene logging anchor not found in {scene_path}")
        scene_text = scene_text.replace(scene_anchor, scene_log, 1)
        scene_path.write_text(scene_text, encoding="utf-8")
        changed = True
    manager_path = root / STRIP_MANAGER
    manager_text = manager_path.read_text(encoding="utf-8")
    if OFFSET_TAG_MARKER not in manager_text and OFFSET_TAG_OLD in manager_text:
        manager_text = manager_text.replace(OFFSET_TAG_OLD, OFFSET_TAG_NEW, 1)
        changed = True
    if SCENE_SCRIM_MARKER not in manager_text and SCENE_SCRIM_OLD in manager_text:
        manager_text = manager_text.replace(SCENE_SCRIM_OLD, SCENE_SCRIM_NEW, 1)
        changed = True
    if STRIP_VISIBILITY_MARKER not in manager_text:
        if "Helium: old-android keeps the bottom tab strip scene overlay visible." in manager_text:
            start = manager_text.index("    // Helium: old-android keeps the bottom tab strip scene overlay visible.")
            end = manager_text.index("\n\n\n    // Helium: bottom-toolbar tabs remain interactive", start)
            manager_text = manager_text[:start] + STRIP_VISIBILITY_NEW.rstrip() + manager_text[end:]
        elif STRIP_VISIBILITY_OLD in manager_text:
            manager_text = manager_text.replace(STRIP_VISIBILITY_OLD, STRIP_VISIBILITY_NEW, 1)
        else:
            raise SystemExit(f"Tab strip scene visibility anchor not found in {manager_path}")
        changed = True
    if "            return (state & StripVisibilityState.OBSCURED) == 0;\n        }\n        return (state & StripVisibilityState.OBSCURED) == 0;" in manager_text:
        manager_text = manager_text.replace(
            "            return (state & StripVisibilityState.OBSCURED) == 0;\n        }\n        return (state & StripVisibilityState.OBSCURED) == 0;",
            "            return true;\n        }\n        return (state & StripVisibilityState.OBSCURED) == 0;",
            1,
        )
        changed = True
    if "isOldAndroidTabStripInteractive() ? mStripFilterArea : null" not in manager_text:
        if STRIP_INTERACTIVE_OBSERVER_OLD not in manager_text:
            raise SystemExit(f"Tab strip interactive observer anchor not found in {manager_path}")
        manager_text = manager_text.replace(
            STRIP_INTERACTIVE_OBSERVER_OLD, STRIP_INTERACTIVE_OBSERVER_NEW, 1
        )
        changed = True
    if "private boolean isOldAndroidTabStripInteractive()" in manager_text and "StripVisibilityState.OBSCURED\n                                | StripVisibilityState.HIDDEN_BY_HEIGHT_TRANSITION" in manager_text:
        manager_text = manager_text.replace(
            "StripVisibilityState.OBSCURED\n                                | StripVisibilityState.HIDDEN_BY_HEIGHT_TRANSITION",
            "StripVisibilityState.HIDDEN_BY_HEIGHT_TRANSITION",
            1,
        )
        changed = True
    if "private boolean isOldAndroidTabStripInteractive()" not in manager_text:
        method_anchor = "    @Override\n    public @Nullable EventFilter getEventFilter() {\n"
        if method_anchor not in manager_text:
            method_anchor = "    public @Nullable EventFilter getEventFilter() {\n"
        if method_anchor not in manager_text:
            raise SystemExit(f"Tab strip interactive method anchor not found in {manager_path}")
        manager_text = manager_text.replace(method_anchor, STRIP_INTERACTIVE_METHOD + method_anchor, 1)
        changed = True
    if SCENE_PADDING_MARKER not in manager_text:
        if SCENE_PADDING_OLD in manager_text:
            manager_text = manager_text.replace(SCENE_PADDING_OLD, SCENE_PADDING_NEW, 1)
            method_anchor = "    @Override\n    public @Nullable EventFilter getEventFilter() {\n"
            if method_anchor not in manager_text:
                method_anchor = "    public @Nullable EventFilter getEventFilter() {\n"
            if method_anchor not in manager_text:
                raise SystemExit(f"Tab strip scene padding method anchor not found in {manager_path}")
            manager_text = manager_text.replace(method_anchor, SCENE_PADDING_METHOD + method_anchor, 1)
            changed = True
        elif SCENE_PADDING_NEW in manager_text:
            method_anchor = "    @Override\n    public @Nullable EventFilter getEventFilter() {\n"
            if method_anchor not in manager_text:
                method_anchor = "    public @Nullable EventFilter getEventFilter() {\n"
            if method_anchor not in manager_text:
                raise SystemExit(f"Tab strip scene padding method anchor not found in {manager_path}")
            manager_text = manager_text.replace(method_anchor, SCENE_PADDING_METHOD + method_anchor, 1)
            changed = True
        elif "mTabStripTreeProvider.pushAndUpdateStrip(" in manager_text:
            raise SystemExit(f"Tab strip scene padding anchor not found in {manager_path}")
    if STRIP_POSITION_REFRESH_MARKER not in manager_text:
        method_anchor = "    @Override\n    public @Nullable EventFilter getEventFilter() {\n"
        if method_anchor not in manager_text:
            method_anchor = "    public @Nullable EventFilter getEventFilter() {\n"
        if method_anchor not in manager_text:
            raise SystemExit(f"Tab strip position refresh anchor not found in {manager_path}")
        manager_text = manager_text.replace(
            method_anchor, STRIP_POSITION_REFRESH_METHOD + method_anchor, 1
        )
        changed = True
    if changed:
        manager_path.write_text(manager_text, encoding="utf-8")
    if 'mBottomTabStripYOffsetDp' not in manager_text:
        manager_text = manager_text.replace(
            STRIP_POSITION_FIELD_ANCHOR, STRIP_POSITION_FIELD_ANCHOR + STRIP_POSITION_FIELD, 1
        )
        changed = True
    if STRIP_POSITION_OFFSET_NEW not in manager_text:
        if STRIP_POSITION_OFFSET_OLD not in manager_text:
            raise SystemExit(f"Tab strip position offset anchor not found in {manager_path}")
        manager_text = manager_text.replace(
            STRIP_POSITION_OFFSET_OLD, STRIP_POSITION_OFFSET_NEW, 1
        )
        changed = True
    if changed:
        manager_path.write_text(manager_text, encoding="utf-8")
    if STRIP_EVENT_MARKER not in manager_text:
        if STRIP_EVENT_PREVIOUS in manager_text:
            manager_text = manager_text.replace(STRIP_EVENT_PREVIOUS, STRIP_EVENT_NEW, 1)
        elif STRIP_EVENT_LEGACY in manager_text:
            manager_text = manager_text.replace(STRIP_EVENT_LEGACY, STRIP_EVENT_NEW, 1)
        elif STRIP_EVENT_OLD in manager_text:
            manager_text = manager_text.replace(STRIP_EVENT_OLD, STRIP_EVENT_NEW, 1)
        else:
            raise SystemExit(f"Tab strip event area anchor not found in {manager_path}")
        changed = True
    if STRIP_EVENT_VISIBLE_ONLY_OLD in manager_text:
        manager_text = manager_text.replace(
            STRIP_EVENT_VISIBLE_ONLY_OLD, STRIP_EVENT_VISIBLE_ONLY_NEW, 1
        )
        changed = True

    for old_text, new_text in (
        (STRIP_EVENT_DIAGNOSTIC_CURRENT_OLD, STRIP_EVENT_DIAGNOSTIC_NEW),
        (STRIP_EVENT_DIAGNOSTIC_OLD, STRIP_EVENT_DIAGNOSTIC_NEW),
        (STRIP_INTERACTIVE_HEIGHT_OLD, STRIP_INTERACTIVE_HEIGHT_NEW),
        (STRIP_INTERACTIVE_HEIGHT_GUARD_OLD, STRIP_INTERACTIVE_HEIGHT_GUARD_NEW),
        (STRIP_EVENT_HEIGHT_OLD, STRIP_EVENT_HEIGHT_NEW),
        (STRIP_EVENT_DIAGNOSTIC_OLD, STRIP_EVENT_DIAGNOSTIC_NEW),
        (STRIP_EVENT_HANDLER_OLD, STRIP_EVENT_HANDLER_NEW),
        (STRIP_EVENT_CLICK_OLD, STRIP_EVENT_CLICK_NEW),
    ):
        if old_text in manager_text:
            manager_text = manager_text.replace(old_text, new_text, 1)
            changed = True
    if "bottomToolbar\n                                        && !mTabStripObscured\n                                        && mScrollableStripHeight > 0" in manager_text:
        manager_text = manager_text.replace(
            "bottomToolbar\n                                        && !mTabStripObscured\n                                        && mScrollableStripHeight > 0",
            "bottomToolbar\n                                        && mScrollableStripHeight > 0",
            1,
        )
        changed = True
    if "mTopPadding, mWidth - mRightPadding, eventBottom" in manager_text:
        manager_text = manager_text.replace(
            "mTopPadding, mWidth - mRightPadding, eventBottom",
            "mTopPadding + eventTop, mWidth - mRightPadding, eventBottom + eventTop",
            1,
        )
        changed = True
    if "e.getX() / mDensity, e.getY() / mDensity - mBottomTabStripYOffsetDp)" in manager_text:
        manager_text = manager_text.replace(
            "e.getX() / mDensity, e.getY() / mDensity - mBottomTabStripYOffsetDp)",
            "e.getX() / mDensity, e.getY() / mDensity)",
            1,
        )
        changed = True
    if "e.getX() / mDensity, e.getY() / mDensity)" in manager_text:
        manager_text = manager_text.replace(
            "e.getX() / mDensity, e.getY() / mDensity)",
            "e.getX() / mDensity, e.getY() / mDensity - mBottomTabStripYOffsetDp)",
            1,
        )
        changed = True

    manager_text, normalized = normalize_strip_touch_routing(manager_text)
    changed |= normalized
    if "    private float mBottomTabStripYOffsetDp;" not in manager_text:
        manager_text = manager_text.replace(
            STRIP_POSITION_FIELD_ANCHOR,
            STRIP_POSITION_FIELD_ANCHOR + STRIP_POSITION_FIELD,
            1,
        )
        changed = True
    if changed:
        manager_path.write_text(manager_text, encoding="utf-8")
    changed |= patch_tab_or_model_changed(root)
    changed |= patch_tab_strip_always_hidden(root)
    changed |= patch_file(root, STRINGS, ((STRING_ANCHOR, STRING_NEW, STRING_MARKER),))
    changed |= patch_file(root, POSITION_CONTROLLER, ((POSITION_OLD, POSITION_NEW, POSITION_MARKER),))
    if (root / TOOLBAR_CONTAINER).is_file():
        toolbar_container_path = root / TOOLBAR_CONTAINER
        toolbar_container_text = toolbar_container_path.read_text(encoding="utf-8")
        toolbar_container_original = toolbar_container_text
        patched_toolbar_container_text = patch_toolbar_container_height(
            toolbar_container_text, toolbar_container_path
        )
        if patched_toolbar_container_text != toolbar_container_text:
            toolbar_container_text = patched_toolbar_container_text
        if TOOLBAR_BUTTON_GESTURE_MARKER not in toolbar_container_text:
            toolbar_container_text, _ = replace_once(
                toolbar_container_text,
                TOOLBAR_BUTTON_GESTURE_OLD,
                TOOLBAR_BUTTON_GESTURE_NEW,
                toolbar_container_path,
                TOOLBAR_BUTTON_GESTURE_MARKER,
            )
        if TOOLBAR_TOP_TOUCH_MARKER not in toolbar_container_text:
            touch_anchor = "    @Override\n    public boolean onTouchEvent(MotionEvent event) {\n"
            intercept_anchor = "    @Override\n    public boolean onInterceptTouchEvent(MotionEvent event) {\n"
            helper_anchor = "    private boolean isOnTabStripInputView(MotionEvent e) {\n"
            if touch_anchor not in toolbar_container_text or intercept_anchor not in toolbar_container_text:
                raise SystemExit(
                    f"Expected ToolbarControlContainer touch anchors in {toolbar_container_path}"
                )
            toolbar_container_text = toolbar_container_text.replace(
                touch_anchor,
                touch_anchor
                + "        // " + TOOLBAR_TOP_TOUCH_MARKER + "\n"
                + "        if (isOutsideTopToolbarView(event)) return false;\n\n",
                1,
            )
            toolbar_container_text = toolbar_container_text.replace(
                intercept_anchor,
                intercept_anchor
                + "        // " + TOOLBAR_TOP_TOUCH_MARKER + "\n"
                + "        if (isOutsideTopToolbarView(event)) return false;\n",
                1,
            )
            if helper_anchor not in toolbar_container_text:
                raise SystemExit(
                    f"Expected ToolbarControlContainer helper anchor in {toolbar_container_path}"
                )
            toolbar_container_text = toolbar_container_text.replace(
                helper_anchor,
                "    // " + TOOLBAR_TOP_TOUCH_MARKER + "\n"
                + TOOLBAR_TOP_TOUCH_METHOD
                + "\n"
                + helper_anchor,
                1,
            )
        if "    }\n    }\n\n    private boolean isOnTabStripInputView" in toolbar_container_text:
            toolbar_container_text = toolbar_container_text.replace(
                "    }\n    }\n\n    private boolean isOnTabStripInputView",
                "    }\n\n    private boolean isOnTabStripInputView",
                1,
            )
        toolbar_touch_complete = (
            "boolean bottomToolbar = mToolbarView != null" in toolbar_container_text
            and "tabButtonHit=%b" in toolbar_container_text
            and "mIsTabSwitcherButtonGesture" in toolbar_container_text
        )
        if TOOLBAR_BOTTOM_HIT_PREVIOUS in toolbar_container_text:
            toolbar_container_text = toolbar_container_text.replace(
                TOOLBAR_BOTTOM_HIT_PREVIOUS, TOOLBAR_BOTTOM_HIT_NEW, 1
            )
        elif TOOLBAR_BOTTOM_HIT_LEGACY in toolbar_container_text:
            toolbar_container_text = toolbar_container_text.replace(
                TOOLBAR_BOTTOM_HIT_LEGACY, TOOLBAR_BOTTOM_HIT_NEW, 1
            )
        elif TOOLBAR_BOTTOM_HIT_MARKER in toolbar_container_text and TOOLBAR_BOTTOM_HIT_OLD in toolbar_container_text:
            toolbar_container_text = toolbar_container_text.replace(
                TOOLBAR_BOTTOM_HIT_OLD, TOOLBAR_BOTTOM_HIT_NEW, 1
            )
        elif TOOLBAR_BOTTOM_HIT_LEGACY in toolbar_container_text:
            toolbar_container_text = toolbar_container_text.replace(
                TOOLBAR_BOTTOM_HIT_LEGACY, TOOLBAR_BOTTOM_HIT_NEW, 1
            )
        elif toolbar_touch_complete:
            pass
        elif TOOLBAR_BOTTOM_HIT_NEW not in toolbar_container_text:
            toolbar_container_text, _ = replace_once(
                toolbar_container_text,
                TOOLBAR_BOTTOM_HIT_OLD,
                TOOLBAR_BOTTOM_HIT_NEW,
                toolbar_container_path,
                TOOLBAR_BOTTOM_HIT_MARKER,
            )
        duplicate_height = (
            "        if (tabSwitcherButtonGesture) return false;\n"
            "\n"
            "        int tabStripHeight = mToolbar.getTabStripHeight();\n"
        )
        if "boolean bottomToolbar = mToolbarView != null" in toolbar_container_text:
            while duplicate_height in toolbar_container_text:
                toolbar_container_text = toolbar_container_text.replace(
                    duplicate_height,
                    "        if (tabSwitcherButtonGesture) return false;\n",
                    1,
                )
        while "    }\n    }\n\n    // Helium: pass touches below the top toolbar to WebContents." in toolbar_container_text:
            toolbar_container_text = toolbar_container_text.replace(
                "    }\n    }\n\n    // Helium: pass touches below the top toolbar to WebContents.",
                "    }\n\n    // Helium: pass touches below the top toolbar to WebContents.",
                1,
            )
        while "    }\n    }\n\n    private boolean isOutsideTopToolbarView" in toolbar_container_text:
            toolbar_container_text = toolbar_container_text.replace(
                "    }\n    }\n\n    private boolean isOutsideTopToolbarView",
                "    }\n\n    private boolean isOutsideTopToolbarView",
                1,
            )
        while "    }\n    }\n\n    private boolean isOnTabStripInputView" in toolbar_container_text:
            toolbar_container_text = toolbar_container_text.replace(
                "    }\n    }\n\n    private boolean isOnTabStripInputView",
                "    }\n\n    private boolean isOnTabStripInputView",
                1,
            )
        toolbar_container_text = patch_toolbar_container_height(
            toolbar_container_text, toolbar_container_path
        )
        if toolbar_container_text != toolbar_container_original:
            toolbar_container_path.write_text(toolbar_container_text, encoding="utf-8")
            changed = True
    compositor_path = root / COMPOSITOR_TOUCH_PATH
    if compositor_path.is_file():
        compositor_text = compositor_path.read_text(encoding="utf-8")
        compositor_original = compositor_text
        method_token = "    public boolean dispatchTouchEvent(MotionEvent e) {"
        method_starts = [m.start() for m in re.finditer(re.escape(method_token), compositor_text)]
        method_start = method_starts[-1] if method_starts else -1
        if method_start < 0:
            print(f"DEBUG PATCH ERROR: compositor dispatch method missing: {compositor_path}", file=sys.stderr)
        else:
            if len(method_starts) > 1:
                duplicate_start = compositor_text.rfind(
                    "    @Override\n    // Helium: compositor touch dispatch diagnostics.\n",
                    0,
                    method_start,
                )
                if duplicate_start >= 0:
                    compositor_text = compositor_text[:duplicate_start] + compositor_text[method_start:]
                    method_start = duplicate_start
            intercept_anchor = "        return mLayoutManager.onInterceptMotionEvent(e, mIsKeyboardShowing, EventType.TOUCH);\n"
            if COMPOSITOR_INTERCEPT_MARKER not in compositor_text:
                if intercept_anchor not in compositor_text:
                    print(f"DEBUG PATCH ERROR: compositor intercept anchor missing: {compositor_path}", file=sys.stderr)
                else:
                    compositor_text = compositor_text.replace(intercept_anchor, COMPOSITOR_INTERCEPT_NEW, 1)
                    changed = True
            consume_anchor = "        boolean consumed = mLayoutManager != null && mLayoutManager.onTouchEvent(e);\n"
            if COMPOSITOR_CONSUME_MARKER not in compositor_text:
                consume_start = compositor_text.find(consume_anchor)
                if consume_start < 0:
                    print(f"DEBUG PATCH ERROR: compositor consume anchor missing: {compositor_path}", file=sys.stderr)
                else:
                    compositor_text = compositor_text[:consume_start] + COMPOSITOR_CONSUME_NEW + compositor_text[consume_start + len(consume_anchor):]
                    changed = True
            handled_anchor = "        boolean handled = super.dispatchTouchEvent(e);\n"
            method_start = compositor_text.rfind(method_token)
            handled_start = compositor_text.find(handled_anchor, method_start)
            if handled_start < 0:
                print(f"DEBUG PATCH ERROR: compositor handled anchor missing: {compositor_path}", file=sys.stderr)
            else:
                diagnostics_start = compositor_text.find(
                    "        // Helium: compositor touch dispatch diagnostics.\n",
                    handled_start + len(handled_anchor),
                )
                update_anchor = "        updateInMotion();\n"
                update_start = compositor_text.find(update_anchor, handled_start + len(handled_anchor))
                if diagnostics_start >= 0 and update_start > diagnostics_start:
                    compositor_text = compositor_text[:diagnostics_start] + COMPOSITOR_TOUCH_NEW + compositor_text[update_start:]
                    changed = True
                else:
                    compositor_text = compositor_text[:handled_start + len(handled_anchor)] + COMPOSITOR_TOUCH_NEW + compositor_text[handled_start + len(handled_anchor):]
                    changed = True
        if compositor_text != compositor_original:
            compositor_path.write_text(compositor_text, encoding="utf-8")
            changed = True
    return changed


if __name__ == "__main__":
    source_root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    changed = patch_source(source_root)
    print("Patched desktop tab-strip settings" if changed else "Desktop tab-strip settings already patched")
