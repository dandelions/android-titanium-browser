import tempfile
import unittest
from pathlib import Path

import patch_old_android_download_api28 as patcher


SOURCE = '''package org.chromium.components.download;

import android.provider.MediaStore.Downloads;

public class DownloadCollectionBridge {
    public static boolean shouldPublishDownload(@JniType("std::string") String filePath) {
        if (filePath == null) return false;
        // Only need to publish downloads that are on primary storage.
        return !sDownloadDelegate.isDownloadOnSDCard(filePath);
    }

    @CalledByNative
    private static boolean fileNameExists(@JniType("std::string") String fileName) {
        return getDownloadUriForFileName(fileName) != null;
    }

    private static Uri pendingUri() {
        return Downloads.EXTERNAL_CONTENT_URI;
    }

    private static Uri finalUri() {
        return Downloads.EXTERNAL_CONTENT_URI;
    }

    @NativeMethods
    interface Natives {}
}
'''


class DownloadApi28PatchTest(unittest.TestCase):
    def test_patch_guards_api_29_collection_and_uses_api_28_query(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            path = root / patcher.BRIDGE
            path.parent.mkdir(parents=True)
            path.write_text(SOURCE, encoding="utf-8")

            self.assertTrue(patcher.patch(root))
            patched = path.read_text(encoding="utf-8")
            self.assertIn("SDK_INT < android.os.Build.VERSION_CODES.Q) return false", patched)
            self.assertIn("SDK_INT < android.os.Build.VERSION_CODES.Q) {", patched)
            self.assertIn('MediaStore.Files.getContentUri("external")', patched)
            self.assertIn("return getDownloadUriForFileName(fileName) != null;", patched)
            self.assertIn("class Api29Downloads", patched)
            self.assertEqual(
                [line.strip() for line in patched.splitlines() if "android.provider.MediaStore.Downloads" in line],
                ["return android.provider.MediaStore.Downloads.EXTERNAL_CONTENT_URI;"],
            )
            self.assertNotIn("import android.provider.MediaStore.Downloads;", patched)
            self.assertFalse(patcher.patch(root))

    def test_patch_migrates_first_version_without_touching_api29_nested_reference(self):
        legacy_source = SOURCE.replace(
            patcher.SHOULD_PUBLISH_OLD, patcher.SHOULD_PUBLISH_NEW, 1
        ).replace(patcher.FILE_NAME_OLD, patcher.FILE_NAME_NEW, 1)
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            path = root / patcher.BRIDGE
            path.parent.mkdir(parents=True)
            path.write_text(legacy_source, encoding="utf-8")
            patcher.patch(root)
            self.assertIn("class Api29Downloads", path.read_text(encoding="utf-8"))
            self.assertFalse(patcher.patch(root))


if __name__ == "__main__":
    unittest.main()
