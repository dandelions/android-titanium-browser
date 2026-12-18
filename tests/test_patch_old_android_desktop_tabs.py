import tempfile
import unittest
from pathlib import Path

import patch_old_android_desktop_tabs as patch


class OldAndroidDesktopTabsPatchTest(unittest.TestCase):
    def _write_sources(self, root: Path) -> None:
        sources = {
            patch.MAIN_SETTINGS: """        return !DeviceInfo.isAutomotive()
                && (DeviceInfo.isFoldable()
                        || !DeviceFormFactor.isNonMultiDisplayContextOnTablet(context));
""",
            patch.ADDRESS_BAR_FRAGMENT: """import androidx.annotation.VisibleForTesting;

import org.chromium.base.DeviceInfo;

        overrideDescriptionIfFoldable();
    }

    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
        overrideDescriptionIfFoldable();
    }

    private void overrideDescriptionIfFoldable() {
""",
            patch.ADDRESS_BAR_XML: patch.XML_ANCHOR,
            patch.ADDRESS_BAR_PREFERENCE: patch.ADDRESS_BAR_SET_OLD,
            patch.POSITION_CONTROLLER: patch.POSITION_OLD,
            patch.MINI_ORIGIN_BAR: """class MiniOriginBarController {
    void hideMiniOriginBar() {
        mSuppressToolbarSceneLayerSupplier.set(false);
    }

    void onEnd() {
        mSuppressToolbarSceneLayerSupplier.set(false);
    }
}
""",
            patch.BOTTOM_SCENE_LAYER: patch.BOTTOM_SCENE_VISIBILITY_OLD,
            patch.LAYOUT_MANAGER: """                    OverscrollGlowCoordinator.getSceneOverlayClass(),
                    StripLayoutHelperManager.class,
                    // The Bookmark Bar will appear to move behind the toolbar during animation.
                    BookmarkBarSceneLayer.class,
                    ReadAloudMiniPlayerSceneLayer.class,
                    TopToolbarOverlayCoordinator.class,
                    // StripLayoutHelperManager should be updated before
                    // ScrollingBottomViewSceneLayer Since ScrollingBottomViewSceneLayer change
                    // the container size, it causes relocation tab strip scene layer.
                    ScrollingBottomViewSceneLayer.class,
""",
            patch.BOTTOM_CONTROLS_MEDIATOR: """class BottomControlsMediator {
    private void setYOffset(int yOffset) {
        int oldYOffset = mModel.get(BottomControlsProperties.Y_OFFSET);
        mModel.set(BottomControlsProperties.Y_OFFSET, yOffset);
    }

    private BrowserControlsStateProvider getBrowserControls() { return null; }
    private WindowAndroid mWindowAndroid;
    private PropertyModel mModel;
}
""",
            patch.TOOLBAR_CONTAINER: patch.TOOLBAR_BUTTON_GESTURE_OLD
            + patch.TOOLBAR_BOTTOM_HIT_OLD
            + patch.TOOLBAR_HEIGHT_ON_MEASURE_OLD
            + patch.TOOLBAR_HEIGHT_ON_SIZE_OLD
            + """
    @Override
    public boolean onTouchEvent(MotionEvent event) {
        // Don't eat the event if we don't have a handler.
        return false;
    }

    @Override
    public boolean onInterceptTouchEvent(MotionEvent event) {
        return false;
    }

    private boolean isOnTabStripInputView(MotionEvent e) {
        return false;
    }
""",
            patch.TOOLBAR_MANAGER: """import android.content.SharedPreferences;

public class ToolbarManager
        implements UrlFocusChangeListener,
                FuseboxControls {
        mActivity = activity;
        mWindowAndroid = windowAndroid;
        int initialTabStripHeight =
                suppressTabStripAtStart ? 0 : mToolbarLayout.getTabStripHeightFromResource();
                        snackbarManager,
                        suppressTabStripAtStart);
            mTabStripTopControlLayer.initializeWithNative(stripLayoutHelperManager);
        if (!BrowserControlsUtils.isForceTopChromeHeightAdjustmentOnStartupEnabled(mActivity)) {
            mTabStripTopControlLayer.set(mToolbar.getTabStripHeight());
        }
    private void updateToolbarSceneLayerSuppression() {
        mSuppressToolbarSceneLayerSupplier.set(mIsXrFsm || mIsVerticalTabsHiddenDueToNarrow);
    }
                    public void onControlsPositionChanged(@ControlsPosition int controlsPosition) {
                        Tab currentTab = mActivityTabProvider.get();
                        applyIncognitoNtpAccessibilityOrder(currentTab);
                    }
        mTabStripTopControlLayer.destroy();
        BottomBarUtils.getBottomBarHeight(
                                mActivity,
                                mToolbarPositionSupplier.get() == ControlsPosition.BOTTOM),
    /** Call to tear down all of the toolbar dependencies. */
""",
            patch.STRINGS: patch.STRING_ANCHOR,
            patch.TAB_STRIP_COORDINATOR: patch.TAB_STRIP_FORCE_OLD,
            patch.TAB_STRIP_HEIGHT_PATH: "import android.view.View;\n" + patch.TAB_STRIP_SIZE_GUARD_OLD + patch.TAB_STRIP_HEIGHT_FORCE_OLD,
            patch.TAB_STRIP_HEIGHT_PATH: patch.TAB_STRIP_SIZE_GUARD_OLD + patch.TAB_STRIP_HEIGHT_FORCE_OLD,
            patch.TABSTRIP_LAYER: (
                "    /** Destroy the instance and remove all dependencies. */\n"
                + "    public void destroy() {\n"
                + "    public void onBrowserControlsOffsetUpdate(int layerYOffset, boolean reachRestingPosition) {\n"
                + patch.TABSTRIP_TOP_HEIGHT_OLD
                + patch.TABSTRIP_VISIBILITY_OLD
                + patch.TABSTRIP_BOTTOM_OLD
            ),
            patch.STRIP_MANAGER: (
                patch.STRIP_MANAGER_NORMALIZED_FILTER
                + patch.STRIP_EVENT_TOUCH_LOCAL_METHOD
                + "                };\n\n        mIsHeaderCustomizationSupported ="
                + patch.STRIP_VISIBILITY_OLD
                + patch.STRIP_POSITION_FIELD_ANCHOR
                + "    private float mSceneLayerYOffset;\n"
                + patch.STRIP_POSITION_OFFSET_OLD
                + patch.STRIP_INTERACTIVE_OBSERVER_OLD
                + patch.STRIP_EVENT_OLD
                + patch.STRIP_EVENT_VISIBLE_ONLY_OLD
                + patch.SCENE_PADDING_OLD
                + "    @Override\n    public @Nullable EventFilter getEventFilter() {\n"
            ),
            patch.TABSTRIP_SCENE_LAYER: (
                "        final boolean visible = yOffset > -layoutHelper.getHeight();\n"
                + "        for (int i = 0; i < stripLayoutTabsToRender.length; i++) {\n"
                + "            final StripLayoutTab st = stripTabs[i];\n"
            ),
        }
        for relative, text in sources.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def test_desktop_tab_strip_respects_hide_setting(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_sources(root)
            self.assertTrue(patch.patch_source(root))
            manager = (root / patch.TOOLBAR_MANAGER).read_text()
            mini_origin = (root / patch.MINI_ORIGIN_BAR).read_text()
            bottom_mediator = (root / patch.BOTTOM_CONTROLS_MEDIATOR).read_text()
            self.assertIn(patch.BOTTOM_CONTROLS_OFFSET_MARKER, bottom_mediator)
            self.assertIn("import org.chromium.base.Log;", bottom_mediator)
            self.assertIn("effectiveYOffset", bottom_mediator)
            self.assertIn("R.dimen.tab_strip_height", bottom_mediator)
            strip_manager = (root / patch.STRIP_MANAGER).read_text()
            # The minimal test fixture omits Chromium's transition scrim block.
            bottom_scene = (root / patch.BOTTOM_SCENE_LAYER).read_text()
            self.assertIn(patch.BOTTOM_SCENE_VISIBILITY_MARKER, bottom_scene)
            self.assertIn("mIsVisible && mCurrentYOffsetPx", bottom_scene)
            overlay_order = (root / patch.LAYOUT_MANAGER).read_text()
            self.assertIn(patch.OVERLAY_ORDER_MARKER, overlay_order)
            self.assertLess(
                overlay_order.index("ScrollingBottomViewSceneLayer.class"),
                overlay_order.index("TopToolbarOverlayCoordinator.class"),
            )
            self.assertLess(
                overlay_order.index("TopToolbarOverlayCoordinator.class"),
                overlay_order.index("StripLayoutHelperManager.class"),
            )
            self.assertIn(patch.MINI_ORIGIN_SUPPRESSION_MARKER, mini_origin)
            self.assertEqual(mini_origin.count("mSuppressToolbarSceneLayerSupplier.set(true);"), 2)
            self.assertNotIn(patch.MINI_ORIGIN_SUPPRESSION_STATE, mini_origin)
            self.assertNotIn(
                "mSuppressToolbarSceneLayerSupplier.set(mShowingMiniOriginBar.getAsBoolean());",
                mini_origin,
            )
            self.assertNotIn("translation != 0 || mShowingMiniOriginBar.getAsBoolean()", mini_origin)
            self.assertFalse(patch.patch_mini_origin_scene_suppression(root))
            toolbar_container = (root / patch.TOOLBAR_CONTAINER).read_text()
            self.assertIn(patch.TOOLBAR_HEIGHT_MARKER, toolbar_container)
            self.assertIn("reportedHeight = mToolbarLayoutHeight + getToolbarHairlineHeight();", toolbar_container)

            coordinator = (root / patch.TAB_STRIP_COORDINATOR).read_text()
            height = (root / patch.TAB_STRIP_HEIGHT_PATH).read_text()
            self.assertIn('getBoolean("hide_desktop_tab_strip", false)', manager)
            self.assertNotIn('getBoolean("helium_hide_desktop_tab_strip", true)', manager)
            self.assertNotIn("isNonMultiDisplayContextOnTablet(mActivity)", manager)
            self.assertIn('getBoolean("hide_desktop_tab_strip", false)', manager)
            fragment = (root / patch.ADDRESS_BAR_FRAGMENT).read_text()
            self.assertIn(
                '.putBoolean("hide_desktop_tab_strip", shouldHide)\n'
                '                                .commit();',
                fragment,
            )
            self.assertNotIn('.putBoolean("hide_desktop_tab_strip", shouldHide)\n'
                             '                                .apply();', fragment)
            self.assertIn("shouldHideDesktopTabStrip());", manager)
            strip_visibility = (root / patch.STRIP_MANAGER).read_text()
            self.assertIn("keep the bottom tab strip visible across page layouts", strip_visibility)
            self.assertNotIn("&& !mTabStripObscured", strip_visibility[strip_visibility.index("public boolean isSceneOverlayTreeShowing()"):strip_visibility.index("private boolean isOldAndroidTabStripInteractive()")])
            self.assertNotIn("|| mTabStripObscured", strip_visibility[strip_visibility.index("private boolean isOldAndroidTabStripInteractive()"):strip_visibility.index("public @Nullable EventFilter getEventFilter()")])
            self.assertNotIn("suppressTabStripAtStart || shouldHideDesktopTabStrip());", manager)
            self.assertIn("mTabStripTopControlLayer.initializeWithNative(stripLayoutHelperManager);\n            syncOldAndroidTabStripState(null);", manager)
            self.assertIn("suppressTabStrip(suppressTabStrip);", manager)
            self.assertIn("getControlsPosition() == ControlsPosition.BOTTOM", manager)
            self.assertIn("onOldAndroidControlsPositionChanged(controlsPosition);", manager)
            self.assertIn("updateToolbarSceneLayerSuppression();", manager)
            self.assertIn("syncOldAndroidTabStripState(null);", manager)
            self.assertIn("syncOldAndroidTabStripState(controlsPosition);", manager)
            self.assertIn(patch.MANAGER_SCENE_SUPPRESSION_MARKER, manager)
            self.assertIn("mToolbarPositionSupplier.get() == ControlsPosition.BOTTOM", manager)
            self.assertIn("|| mIsTablet);", manager)
            self.assertIn("boolean suppressTabStrip = hideTabStrip;", manager)
            self.assertNotIn("if (!suppressTabStrip)", manager)
            self.assertEqual(manager.count("forceOldAndroidVisibilityRefresh();"), 2)
            self.assertEqual(manager.count("mTopControlsStacker.requestLayerUpdateSync(/* requireAnimate= */ false);"), 2)
            self.assertIn("onLayoutWidthChanged(controlContainerView().getWidth(), Callsite.LAYOUT_CHANGE);", coordinator)
            self.assertIn("maybeUpdateTabStripVisibility(/* isVerticalTabToggle= */ true);", height)
            layer = (root / patch.TABSTRIP_LAYER).read_text()
            strip_manager = (root / patch.STRIP_MANAGER).read_text()
            self.assertIn("Keep the tab strip's real layer height", layer)
            self.assertIn("if (mBrowserControls.getControlsPosition() == ControlsPosition.BOTTOM)", layer)
            self.assertIn("return mSupplier.get();", layer)
            self.assertIn("? TopControlVisibility.VISIBLE", layer)
            self.assertIn(": TopControlVisibility.HIDDEN", layer)
            self.assertIn("isOldAndroidTabStripInteractive()", strip_manager)
            self.assertIn("HIDDEN_BY_HEIGHT_TRANSITION", strip_manager)
            self.assertIn("mScrollableStripHeight > 0", strip_manager)
            self.assertNotIn("!mTabStripObscured", strip_manager[strip_manager.index("public boolean isSceneOverlayTreeShowing()"):strip_manager.index("private boolean isOldAndroidTabStripInteractive()")])
            self.assertIn("mScrollableStripHeight <= 0", strip_manager)
            self.assertNotIn("|| mTabStripObscured", strip_manager[strip_manager.index("private boolean isOldAndroidTabStripInteractive()"):strip_manager.index("public @Nullable EventFilter getEventFilter()")])
            self.assertIn("mTopPadding + mScrollableStripHeight", strip_manager)
            self.assertNotIn("getStripVisibilityStateSupplier().get() == StripVisibilityState.VISIBLE", strip_manager)
            self.assertIn(patch.TABSTRIP_BOTTOM_MARKER, layer)
            self.assertIn("effectiveHeight = mSupplier.get();", layer)
            self.assertIn("private android.view.@Nullable View mPositionToolbar;", layer)
            self.assertIn("mPositionToolbar.getLocationOnScreen(mPositionToolbarLocation)", layer)
            self.assertIn("mPositionCompositor.getLocationOnScreen(mPositionCompositorLocation)", layer)
            self.assertIn("mPositionToolbarLocation[1] - mPositionCompositorLocation[1] - effectiveHeight", layer)
            self.assertIn(patch.POSITION_MANAGER_CALL, manager)
            self.assertIn("addOnPreDrawListener(mPositionPreDraw)", layer)
            self.assertIn("removeOnPreDrawListener(mPositionPreDraw)", layer)
            self.assertIn("removeOnAttachStateChangeListener(mPositionAttachListener)", layer)
            self.assertIn("clearOldAndroidPositionViews();", layer)
            self.assertIn("updateSceneLayerOffset(mPositionStackerOffset);", layer)
            self.assertIn(patch.STRIP_POSITION_REFRESH_MARKER, strip_manager)
            self.assertIn(patch.SCENE_PADDING_MARKER, strip_manager)
            self.assertIn("float sceneTopPadding = bottomToolbar ? 0 : mTopPadding;", strip_manager)
            self.assertIn("mBottomTabStripYOffsetDp = 0;", strip_manager)
            self.assertIn("mStripTransitionScrimOpacity = 0f;", strip_manager)
            self.assertIn("pushAndUpdateStrip(mSceneLayerYOffset, mSceneLayerVisibleHeight);", strip_manager)
            scene = (root / patch.TABSTRIP_SCENE_LAYER).read_text()
            self.assertIn("Helium: log tab strip scene frame state.", scene)
            self.assertNotIn("keep the visible tab strip at the top", layer)
            self.assertEqual(layer.count('"old-android tab layer position=%s height=%d yOffset=%d'), 1)
            self.assertIn(patch.STRIP_VISIBILITY_MARKER, strip_manager)
            self.assertIn(patch.STRIP_EVENT_MARKER, strip_manager)
            self.assertIn("mTopPadding + mScrollableStripHeight", strip_manager)
            self.assertIn("Math.min(getHeight(), visibleViewportOffsetY)", strip_manager)
            self.assertIn("mTopPadding + eventTop", strip_manager)
            self.assertIn("eventBottom + eventTop", strip_manager)
            self.assertIn("mScrollableStripHeight > 0", strip_manager)
            toolbar_container = (root / patch.TOOLBAR_CONTAINER).read_text()
            self.assertIn("eventY >= top && eventY < top + tabStripHeight", toolbar_container)
            self.assertNotIn("eventY >= bottom - tabStripHeight", toolbar_container)
            self.assertIn("private boolean mIsTabSwitcherButtonGesture;", toolbar_container)
            self.assertIn("boolean bottomToolbar = mToolbarView != null", toolbar_container)
            self.assertIn("if (!bottomToolbar) return false;", toolbar_container)
            self.assertIn("mIsTabSwitcherButtonGesture = isOnTabSwitcherButton(e);", toolbar_container)
            self.assertIn("if (tabSwitcherButtonGesture) return false;", toolbar_container)
            self.assertIn("boolean tabSwitcherButtonHit = bottomHit && isOnTabSwitcherButton(e);", toolbar_container)
            self.assertIn("if (bottomHit && !tabSwitcherButtonHit) return true;", toolbar_container)
            self.assertIn(patch.TOOLBAR_TOP_TOUCH_MARKER, toolbar_container)
            self.assertIn("if (isOutsideTopToolbarView(event)) return false;", toolbar_container)
            self.assertIn("getLocationOnScreen(containerLocation);", toolbar_container)
            self.assertIn("mToolbarView.getLocationOnScreen(toolbarLocation);", toolbar_container)
            self.assertIn("boolean toolbarAtBottom = toolbarLocation[1] > containerLocation[1];", toolbar_container)
            self.assertNotIn("    }\n    }\n\n    private boolean isOnTabStripInputView", toolbar_container)
            self.assertIn("findViewById(R.id.tab_switcher_button)", toolbar_container)
            self.assertIn("tabButtonHit=%b", toolbar_container)
            self.assertIn("mBottomTabStripYOffsetDp", strip_manager)
            self.assertNotIn("mForceFadeInStrip = true;", strip_manager)
            self.assertIn("dispatch bottom tab strip events in strip-local coordinates", strip_manager)
            self.assertIn("e.offsetLocation(0, -offsetPx);", strip_manager)
            self.assertIn("return super.onTouchEventInternal(e);", strip_manager)
            self.assertIn("mBottomTabStripYOffsetDp", strip_manager)
            self.assertNotIn("mControlContainer.getTop() / mDensity", strip_manager)
            self.assertIn("getTabStripHeightFromResource()", manager)
            self.assertIn("syncOldAndroidTabStripState(null);", manager)
            self.assertIn("requestLayout", manager)
            self.assertNotIn("return true;", manager[manager.index("private boolean shouldHideDesktopTabStrip()"):manager.index("private boolean shouldHideDesktopTabStrip()") + 260])
            self.assertFalse(patch.patch_source(root))

    def test_migrates_marked_legacy_toolbar_hit_test(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_sources(root)
            patch.patch_source(root)
            container_path = root / patch.TOOLBAR_CONTAINER
            current = container_path.read_text(encoding="utf-8")
            legacy = current.replace(
                "        boolean bottomToolbar = mToolbarView != null\n"
                "                && mToolbarView.getTop() >= tabStripHeight;\n"
                "        if (!bottomToolbar) return false;\n",
                patch.TOOLBAR_BOTTOM_HIT_LEGACY,
                1,
            )
            container_path.write_text(legacy, encoding="utf-8")

            self.assertTrue(patch.patch_source(root))
            upgraded = container_path.read_text(encoding="utf-8")
            self.assertIn("mIsTabSwitcherButtonGesture = isOnTabSwitcherButton(e);", upgraded)
            self.assertIn("eventY >= top && eventY < top + tabStripHeight", upgraded)
            self.assertNotIn("eventY >= bottom - tabStripHeight", upgraded)
            self.assertFalse(patch.patch_source(root))

    def test_migrates_previous_container_root_hotfix(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_sources(root)
            patch.patch_source(root)
            manager_path = root / patch.TOOLBAR_MANAGER
            layer_path = root / patch.TABSTRIP_LAYER
            manager_path.write_text(manager_path.read_text().replace(patch.POSITION_MANAGER_CALL, ""))
            layer = layer_path.read_text().replace(patch.POSITIONING_FIELDS, "")
            layer = layer.replace("        clearOldAndroidPositionViews();\n", "")
            layer = layer.replace("        mPositionStackerOffset = layerYOffset;\n", "")
            start = patch.TABSTRIP_BOTTOM_NEW.index('            if (mPositionToolbar')
            end = patch.TABSTRIP_BOTTOM_NEW.index('\n        }\n        Log.i(', start)
            layer = layer.replace(patch.TABSTRIP_BOTTOM_NEW[start:end] + '\n', patch.POSITION_OLD_COORDINATES)
            layer_path.write_text(layer)
            self.assertTrue(patch.patch_source(root))
            result = layer_path.read_text()
            self.assertNotIn(patch.POSITION_OLD_COORDINATES, result)
            self.assertIn("mPositionToolbarLocation[1] - mPositionCompositorLocation[1] - effectiveHeight", result)
            self.assertEqual(result.count("private android.view.@Nullable View mPositionToolbar;"), 1)
            self.assertFalse(patch.patch_source(root))

    def test_upgrades_legacy_hidden_default(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_sources(root)
            self.assertTrue(patch.patch_source(root))
            manager_path = root / patch.TOOLBAR_MANAGER
            current = manager_path.read_text(encoding="utf-8")
            legacy = current.replace(
                'getBoolean("hide_desktop_tab_strip", false)',
                'getBoolean("hide_desktop_tab_strip", true)',
                1,
            )
            manager_path.write_text(legacy, encoding="utf-8")
            self.assertTrue(patch.patch_source(root))
            upgraded = manager_path.read_text(encoding="utf-8")
            self.assertIn('getBoolean("hide_desktop_tab_strip", false)', upgraded)
            self.assertNotIn('getBoolean("hide_desktop_tab_strip", true)', upgraded)
            self.assertFalse(patch.patch_source(root))

    def test_upgrades_always_true_should_hide_desktop_tab_strip(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_sources(root)
            self.assertTrue(patch.patch_source(root))
            manager_path = root / patch.TOOLBAR_MANAGER
            text = manager_path.read_text(encoding="utf-8")
            method_start = text.index("    private boolean shouldHideDesktopTabStrip() {\n")
            method_end = text.index(patch.MANAGER_METHOD_ANCHOR, method_start)
            stale = (
                "    private boolean shouldHideDesktopTabStrip() {\n"
                "        return true;\n"
                "    }\n\n"
            )
            manager_path.write_text(text[:method_start] + stale + text[method_end:], encoding="utf-8")

            self.assertTrue(patch.patch_source(root))
            upgraded = manager_path.read_text(encoding="utf-8")
            self.assertNotIn("isNonMultiDisplayContextOnTablet(mActivity)", upgraded)
            self.assertIn("suppressTabStrip(suppressTabStrip);", upgraded)
            self.assertFalse(patch.patch_source(root))

    def test_upgrades_desktop_only_settings_visibility(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_sources(root)
            self.assertTrue(patch.patch_source(root))
            fragment_path = root / patch.ADDRESS_BAR_FRAGMENT
            text = fragment_path.read_text(encoding="utf-8")
            fragment_path.write_text(
                text.replace(patch.FRAGMENT_UPDATE_METHOD, patch.FRAGMENT_UPDATE_METHOD_LEGACY, 1),
                encoding="utf-8",
            )

            self.assertTrue(patch.patch_source(root))
            upgraded = fragment_path.read_text(encoding="utf-8")
            self.assertIn("isNonMultiDisplayContextOnTablet(getContext())", upgraded)
            self.assertFalse(patch.patch_source(root))

    def test_patches_modern_address_bar_fragment_shape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_sources(root)
            fragment = root / patch.ADDRESS_BAR_FRAGMENT
            fragment.write_text(
                "import org.chromium.base.DeviceInfo;\n"
                "class AddressBarSettingsFragment {\n"
                "    void onCreatePreferences() {\n"
                "        overrideDescriptionIfFoldable();\n"
                "    }\n"
                "    private void overrideDescriptionIfFoldable() {\n"
                "    }\n"
                "}\n",
                encoding="utf-8",
            )

            self.assertTrue(patch.patch_source(root))
            result = fragment.read_text(encoding="utf-8")
            self.assertIn("updateHideDesktopTabsPreference();", result)
            self.assertIn(patch.FRAGMENT_MARKER, result)
            self.assertFalse(patch.patch_source(root))

    def test_v158_main_settings_keeps_address_bar_option_available(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_sources(root)
            main_settings = root / patch.MAIN_SETTINGS
            main_settings.write_text(patch.MAIN_V158_OLD)

            self.assertTrue(patch.patch_main_settings(root))
            result = main_settings.read_text()
            self.assertIn(patch.MAIN_MARKER, result)
            self.assertIn("        return true;", result)
            self.assertNotIn("shouldMoveToolbarSettingsToAppearance", result)
            self.assertFalse(patch.patch_main_settings(root))

    def test_patches_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_sources(root)

            self.assertTrue(patch.patch_source(root))
            first = {
                relative: (root / relative).read_text(encoding="utf-8")
                for relative in (
                    patch.MAIN_SETTINGS,
                    patch.ADDRESS_BAR_FRAGMENT,
                    patch.ADDRESS_BAR_XML,
                    patch.ADDRESS_BAR_PREFERENCE,
                    patch.POSITION_CONTROLLER,
                    patch.TOOLBAR_MANAGER,
                    patch.STRINGS,
                )
            }
            self.assertIn(patch.MAIN_MARKER, first[patch.MAIN_SETTINGS])
            self.assertIn(patch.XML_MARKER, first[patch.ADDRESS_BAR_XML])
            self.assertIn(patch.MANAGER_MARKER, first[patch.TOOLBAR_MANAGER])
            self.assertIn(patch.POSITION_MARKER, first[patch.POSITION_CONTROLLER])
            self.assertIn(patch.ADDRESS_BAR_SET_MARKER, first[patch.ADDRESS_BAR_PREFERENCE])
            self.assertIn(patch.STRING_MARKER, first[patch.STRINGS])

            self.assertFalse(patch.patch_source(root))
            self.assertEqual(
                first,
                {
                    relative: (root / relative).read_text(encoding="utf-8")
                    for relative in first
                },
            )


if __name__ == "__main__":
    unittest.main()
