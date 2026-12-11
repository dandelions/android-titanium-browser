import tempfile
import unittest
from pathlib import Path

import patch_old_android_location_bar_layout as patch


class OldAndroidLocationBarLayoutPatchTest(unittest.TestCase):
    def _write_toolbar_phone(self, root: Path, text: str) -> Path:
        path = root / patch.TOOLBAR_PHONE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def _write_layout_sources(self, root: Path) -> None:
        for relative in (patch.TOOLBAR_TABLET_LAYOUT, patch.CONTROL_CONTAINER_LAYOUT):
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '        android:layout_marginTop="@dimen/tab_strip_height"\n',
                encoding="utf-8",
            )

    def _write_toolbar_control_container(self, root: Path) -> Path:
        self._write_layout_sources(root)
        path = root / patch.TOOLBAR_CONTROL_CONTAINER
        path.parent.mkdir(parents=True, exist_ok=True)
        top_coordinator = root / patch.TOP_TOOLBAR_COORDINATOR
        top_coordinator.parent.mkdir(parents=True, exist_ok=True)
        top_coordinator.write_text(patch.TOP_TOOLBAR_MARGIN_OLD + "\n", encoding="utf-8")
        path.write_text(
            patch.TABLET_BOTTOM_STRIP_OLD
            + patch.TABLET_BOTTOM_MEASURE_OLD
            + patch.TABLET_RUNTIME_DIAGNOSTIC_OLD
            + patch.TABLET_BOTTOM_CONTAINER_OLD
            + patch.TRANSITION_OLD
            + patch.TABLET_RUNTIME_OLD,
            encoding="utf-8",
        )
        return path

    def test_migrates_constructor_return_guard(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            location_bar = root / patch.LOCATION_BAR_TABLET
            toolbar_manager = root / patch.TOOLBAR_MANAGER
            location_bar.parent.mkdir(parents=True)
            toolbar_manager.parent.mkdir(parents=True)
            self._write_toolbar_control_container(root)
            self._write_toolbar_phone(root, patch.NTP_ORIGINAL_OMNIBOX)
            location_bar.write_text(
                patch.METHOD_ANCHOR + "    }\n", encoding="utf-8"
            )
            toolbar_manager.write_text(
                "class ToolbarManager {\n"
                + patch.TOOLBAR_PROGRESS_OLD_GUARD
                + patch.TOOLBAR_MARGIN_ANCHOR
                + patch.TOOLBAR_TABLET_MARGIN_ANCHOR
                + patch.TOOLBAR_TABLET_MARGIN_ANCHOR
                + "}\n",
                encoding="utf-8",
            )

            self.assertTrue(patch.patch_source(root))
            result = toolbar_manager.read_text(encoding="utf-8")
            self.assertNotIn("                return;", result)
            self.assertIn(patch.TOOLBAR_MARKER, result)
            self.assertFalse(patch.patch_source(root))

    def test_upgrades_existing_toolbar_patch_with_tablet_layout_guards(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            location_bar = root / patch.LOCATION_BAR_TABLET
            toolbar_manager = root / patch.TOOLBAR_MANAGER
            location_bar.parent.mkdir(parents=True)
            toolbar_manager.parent.mkdir(parents=True)
            self._write_toolbar_control_container(root)
            self._write_toolbar_phone(root, patch.NTP_ORIGINAL_OMNIBOX)
            location_bar.write_text(patch.MARKER + "\n", encoding="utf-8")
            toolbar_manager.write_text(
                "class ToolbarManager {\n"
                + patch.TOOLBAR_MARKER
                + "\n"
                + patch.TOOLBAR_TABLET_MARGIN_ANCHOR
                + patch.TOOLBAR_TABLET_MARGIN_ANCHOR
                + "}\n",
                encoding="utf-8",
            )

            self.assertTrue(patch.patch_source(root))
            result = toolbar_manager.read_text(encoding="utf-8")
            self.assertEqual(2, result.count(patch.TOOLBAR_TABLET_MARGIN_MARKER))
            self.assertEqual(2, result.count("instanceof ViewGroup.MarginLayoutParams"))
            self.assertFalse(patch.patch_source(root))

    def test_patches_location_bar_and_toolbar_layouts_idempotently(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            location_bar = root / patch.LOCATION_BAR_TABLET
            toolbar_manager = root / patch.TOOLBAR_MANAGER
            location_bar.parent.mkdir(parents=True)
            toolbar_manager.parent.mkdir(parents=True)
            self._write_toolbar_control_container(root)
            self._write_toolbar_phone(root, patch.NTP_ORIGINAL_OMNIBOX)
            location_bar.write_text(
                "class LocationBarTablet {\n"
                "    private void adjustBackgroundForSuggestions() {\n"
                "        FrameLayout.LayoutParams layoutParams = (FrameLayout.LayoutParams) getLayoutParams();\n"
                "    }\n"
                "}\n",
                encoding="utf-8",
            )
            toolbar_manager.write_text(
                "class ToolbarManager {\n"
                "    void progress() {\n"
                "            CoordinatorLayout.LayoutParams progressBarParams =\n"
                "                    (CoordinatorLayout.LayoutParams) progressBarStub.getLayoutParams();\n"
                "            progressBarParams.gravity = Gravity.BOTTOM;\n"
                "            progressBarStub.setLayoutParams(progressBarParams);\n"
                "    }\n"
                "    void margin() {\n"
                "        final ViewGroup.MarginLayoutParams layoutParams =\n"
                "                ((ViewGroup.MarginLayoutParams) mControlContainer.getLayoutParams());\n"
                "    }\n"
                "    void toolbarTabletMargins() {\n"
                + patch.TOOLBAR_TABLET_MARGIN_ANCHOR
                + "    }\n"
                "    void toolbarTabletMarginChanged() {\n"
                + patch.TOOLBAR_TABLET_MARGIN_ANCHOR
                + "    }\n"
                "}\n",
                encoding="utf-8",
            )

            self.assertTrue(patch.patch_source(root))
            first_location_bar = location_bar.read_text(encoding="utf-8")
            first_toolbar_manager = toolbar_manager.read_text(encoding="utf-8")
            self.assertIn(patch.MARKER, first_location_bar)
            self.assertIn(patch.TOOLBAR_MARKER, first_toolbar_manager)
            self.assertIn("instanceof CoordinatorLayout.LayoutParams", first_toolbar_manager)
            self.assertIn("instanceof ViewGroup.MarginLayoutParams", first_toolbar_manager)

            self.assertFalse(patch.patch_source(root))
            self.assertEqual(first_location_bar, location_bar.read_text(encoding="utf-8"))
            self.assertEqual(first_toolbar_manager, toolbar_manager.read_text(encoding="utf-8"))


    def test_removes_tablet_tab_strip_space_for_bottom_toolbar(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            location_bar = root / patch.LOCATION_BAR_TABLET
            toolbar_manager = root / patch.TOOLBAR_MANAGER
            location_bar.parent.mkdir(parents=True)
            toolbar_manager.parent.mkdir(parents=True)
            self._write_toolbar_control_container(root)
            self._write_toolbar_phone(root, patch.NTP_ORIGINAL_OMNIBOX)
            location_bar.write_text(patch.MARKER + "\n", encoding="utf-8")
            toolbar_manager.write_text(
                patch.TOOLBAR_MARKER + "\n"
                + patch.TOOLBAR_TABLET_MARGIN_GUARD + "\n"
                + patch.TOOLBAR_TABLET_MARGIN_GUARD + "\n",
                encoding="utf-8",
            )

            self.assertTrue(patch.patch_source(root))
            container = (root / patch.TOOLBAR_CONTROL_CONTAINER).read_text(encoding="utf-8")
            self.assertIn(patch.TABLET_BOTTOM_STRIP_MARKER, container)
            self.assertIn("effectiveTabStripHeight", container)
            self.assertIn(patch.TABLET_BOTTOM_MEASURE_MARKER, container)
            self.assertIn("setMinimumHeight(mToolbarLayoutHeight + getToolbarHairlineHeight())", container)
            self.assertIn(patch.TABLET_BOTTOM_CONTAINER_MARKER, container)
            self.assertIn("!oldAndroidTabletToolbar", container)
            self.assertIn(patch.TRANSITION_MARKER, container)
            self.assertIn("oldAndroidTabletToolbar ? 0 : mToolbar.getTabStripHeight()", container)
            self.assertIn(patch.TABLET_RUNTIME_MARKER, container)
            self.assertIn("mTabStripHeight = oldAndroidHideStrip ? 0 : tabStripHeight;", container)
            tablet_layout = (root / patch.TOOLBAR_TABLET_LAYOUT).read_text(encoding="utf-8")
            control_layout = (root / patch.CONTROL_CONTAINER_LAYOUT).read_text(encoding="utf-8")
            self.assertNotIn("layout_marginTop=\"@dimen/tab_strip_height\"", tablet_layout)
            self.assertNotIn("control_container_height", control_layout)
            self.assertFalse(patch.patch_source(root))

    def test_deduplicates_and_upgrades_stale_tablet_control_container(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            location_bar = root / patch.LOCATION_BAR_TABLET
            toolbar_manager = root / patch.TOOLBAR_MANAGER
            location_bar.parent.mkdir(parents=True)
            toolbar_manager.parent.mkdir(parents=True)
            self._write_layout_sources(root)
            self._write_toolbar_phone(root, patch.NTP_ORIGINAL_OMNIBOX)
            location_bar.write_text(patch.MARKER + "\n", encoding="utf-8")
            toolbar_manager.write_text(
                patch.TOOLBAR_MARKER
                + "\n"
                + patch.TOOLBAR_TABLET_MARGIN_GUARD
                + "\n"
                + patch.TOOLBAR_TABLET_MARGIN_GUARD
                + "\n",
                encoding="utf-8",
            )
            coordinator_path = root / patch.TOP_TOOLBAR_COORDINATOR
            coordinator_path.parent.mkdir(parents=True, exist_ok=True)
            coordinator_path.write_text(patch.TOP_TOOLBAR_MARGIN_OLD + "\n", encoding="utf-8")
            container_path = root / patch.TOOLBAR_CONTROL_CONTAINER
            container_path.parent.mkdir(parents=True, exist_ok=True)
            container_path.write_text(
                patch.TABLET_RUNTIME_LEGACY
                + patch.TABLET_BOTTOM_STRIP_UNCONDITIONAL
                + patch.TABLET_BOTTOM_STRIP_EFFECTIVE_TAIL
                + patch.TABLET_BOTTOM_MEASURE_LEGACY
                + patch.TABLET_BOTTOM_CONTAINER_UNCONDITIONAL
                + patch.TRANSITION_UNCONDITIONAL,
                encoding="utf-8",
            )

            self.assertTrue(patch.patch_source(root))
            container = container_path.read_text(encoding="utf-8")
            self.assertEqual(container.count(patch.TABLET_BOTTOM_STRIP_EFFECTIVE_TAIL), 1)
            self.assertEqual(container.count("int toolbarViewTopMargin ="), 1)
            self.assertIn("mToolbar.getTabStripHeight() == 0", container)
            self.assertIn("int toolbarViewTopMargin = 0;", container)
            self.assertNotIn("ChromeFeatureList.sToolbarSnapshotRefactor.isEnabled() ? 0 : effectiveTabStripHeight", container)
            coordinator = (root / patch.TOP_TOOLBAR_COORDINATOR).read_text(encoding="utf-8")
            self.assertIn(patch.TOP_TOOLBAR_MARGIN_MARKER, coordinator)
            self.assertIn("mControlContainer.mutateToolbarLayoutParams().topMargin = 0;", coordinator)
            self.assertFalse(patch.patch_source(root))

    def test_restores_original_ntp_omnibox_lookup(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            location_bar = root / patch.LOCATION_BAR_TABLET
            toolbar_manager = root / patch.TOOLBAR_MANAGER
            location_bar.parent.mkdir(parents=True)
            toolbar_manager.parent.mkdir(parents=True)
            self._write_toolbar_control_container(root)
            location_bar.write_text(patch.MARKER + "\n", encoding="utf-8")
            toolbar_manager.write_text(
                "class ToolbarManager {\n"
                + patch.TOOLBAR_MARKER
                + "\n"
                + patch.TOOLBAR_TABLET_MARGIN_ANCHOR
                + patch.TOOLBAR_TABLET_MARGIN_ANCHOR
                + "}\n",
                encoding="utf-8",
            )
            toolbar_phone = self._write_toolbar_phone(root, patch.NTP_FORCED_OMNIBOX)

            self.assertTrue(patch.patch_source(root))
            phone = toolbar_phone.read_text(encoding="utf-8")
            self.assertIn("getNewTabPageDelegate().isLocationBarShown()", phone)
            self.assertNotIn("return false;", phone)

            self.assertFalse(patch.patch_source(root))


if __name__ == "__main__":
    unittest.main()
