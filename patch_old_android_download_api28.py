#!/usr/bin/env python3
"""Keep Android 9 downloads out of the API 29 MediaStore collection."""

from pathlib import Path
import sys


BRIDGE = Path(
    "components/download/internal/common/android/java/src/org/chromium/components/download/"
    "DownloadCollectionBridge.java"
)
MARKER = "Helium: avoid the API 29 download collection on Android 9."
SHOULD_PUBLISH_OLD = """    public static boolean shouldPublishDownload(@JniType(\"std::string\") String filePath) {
        if (filePath == null) return false;
        // Only need to publish downloads that are on primary storage.
        return !sDownloadDelegate.isDownloadOnSDCard(filePath);
    }
"""
SHOULD_PUBLISH_NEW = """    public static boolean shouldPublishDownload(@JniType(\"std::string\") String filePath) {
        // Helium: avoid the API 29 download collection on Android 9.
        if (android.os.Build.VERSION.SDK_INT < android.os.Build.VERSION_CODES.Q) return false;
        if (filePath == null) return false;
        // Only need to publish downloads that are on primary storage.
        return !sDownloadDelegate.isDownloadOnSDCard(filePath);
    }
"""
FILE_NAME_OLD = """    @CalledByNative
    private static boolean fileNameExists(@JniType(\"std::string\") String fileName) {
        return getDownloadUriForFileName(fileName) != null;
    }
"""
FILE_NAME_NEW = """    @CalledByNative
    private static boolean fileNameExists(@JniType(\"std::string\") String fileName) {
        // Helium: avoid the API 29 download collection on Android 9.
        if (android.os.Build.VERSION.SDK_INT < android.os.Build.VERSION_CODES.Q) {
            return getFileUriForFileName(fileName) != null;
        }
        return getDownloadUriForFileName(fileName) != null;
    }

    private static @Nullable Uri getFileUriForFileName(String fileName) {
        Cursor cursor = null;
        Uri uri = MediaStore.Files.getContentUri(\"external\");
        try {
            cursor =
                    ContextUtils.getApplicationContext()
                            .getContentResolver()
                            .query(
                                    uri,
                                    new String[] {BaseColumns._ID},
                                    \"_display_name LIKE ?1\",
                                    new String[] {fileName},
                                    null);
            if (cursor != null && cursor.moveToNext()) {
                return ContentUris.withAppendedId(
                        uri, cursor.getInt(cursor.getColumnIndexOrThrow(BaseColumns._ID)));
            }
        } catch (Exception e) {
            Log.e(TAG, \"Unable to check file name existence on Android 9.\", e);
        } finally {
            if (cursor != null) cursor.close();
        }
        return null;
    }
"""


def patch(root: Path) -> bool:
    path = root / BRIDGE
    if not path.is_file():
        raise SystemExit(f"Expected Chromium file not found: {path}")
    text = path.read_text(encoding="utf-8")
    if MARKER in text:
        print(f"DOWNLOAD_API28_ALREADY_PATCHED {path}")
        return False
    if SHOULD_PUBLISH_OLD not in text:
        raise SystemExit(f"shouldPublishDownload anchor not found in {path}")
    if FILE_NAME_OLD not in text:
        raise SystemExit(f"fileNameExists anchor not found in {path}")
    text = text.replace(SHOULD_PUBLISH_OLD, SHOULD_PUBLISH_NEW, 1)
    text = text.replace(FILE_NAME_OLD, FILE_NAME_NEW, 1)
    path.write_text(text, encoding="utf-8")
    print(f"DOWNLOAD_API28_PATCHED {path}")
    return True


if __name__ == "__main__":
    patch(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
