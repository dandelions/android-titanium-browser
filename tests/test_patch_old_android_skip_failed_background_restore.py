import tempfile
import unittest
from pathlib import Path

import patch_old_android_skip_failed_background_restore as patch


class SkipFailedBackgroundRestoreTest(unittest.TestCase):
    def test_migrates_legacy_early_return_to_complete_method(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / patch.TARGET
            path.parent.mkdir(parents=True)
            path.write_text(
                patch.MARKER + "\n" + patch.BACKGROUND_RESTORE_STALE_BLOCK,
                encoding="utf-8",
            )

            self.assertTrue(patch.patch_source_tree(root))
            result = path.read_text(encoding="utf-8")
            self.assertIn(patch.BACKGROUND_RESTORE_REPLACEMENT, result)
            self.assertNotIn("return;", result)
            self.assertNotIn("BackgroundTabRestorationHelper.restoreRemainingBackgroundTabs", result)
            self.assertFalse(patch.patch_source_tree(root))

    def test_skips_background_state_during_startup(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / patch.TARGET
            path.parent.mkdir(parents=True)
            path.write_text(
                patch.ANCHOR
                + "\n"
                + patch.BACKGROUND_RESTORE_ANCHOR,
                encoding="utf-8",
            )
            self.assertTrue(patch.patch_source_tree(root))
            result = path.read_text(encoding="utf-8")
            self.assertIn(patch.MARKER, result)
            self.assertIn("!setAsActive", result)
            self.assertIn("mLoadInProgress", result)
            self.assertIn("Skipping startup background TabState", result)
            self.assertIn(patch.BACKGROUND_RESTORE_MARKER, result)
            self.assertIn("mRemainingBackgroundTabIds = Collections.emptySet();", result)
            self.assertFalse(patch.patch_source_tree(root))


if __name__ == "__main__":
    unittest.main()
