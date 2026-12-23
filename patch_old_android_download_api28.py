#!/usr/bin/env python3
"""Keep Android 9 downloads out of the API 29 MediaStore collection."""

from pathlib import Path
import sys


BRIDGE = Path(
    "components/download/internal/common/android/java/src/org/chromium/components/download/"
    "DownloadCollectionBridge.java"
)
MARKER = "Helium: isolate API 29 download collection references."
LEGACY_MARKER = "Helium: avoid the API 29 download collection on Android 9."
OLD_DOWNLOADS_URI = "Downloads.EXTERNAL_CONTENT_URI"
NEW_DOWNLOADS_URI = "Api29Downloads.getExternalContentUri()"
NESTED_API_CLASS = """    private static final class Api29Downloads {
        // Keep the API 29 type reference in a class that Android 9 loads only when called.
        private static Uri getExternalContentUri() {
            return android.provider.MediaStore.Downloads.EXTERNAL_CONTENT_URI;
        }
    }

"""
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
    changed = False

    if "import android.provider.MediaStore.Downloads;\n" in text:
        text = text.replace("import android.provider.MediaStore.Downloads;\n", "", 1)
        changed = True

    if MARKER not in text:
        if SHOULD_PUBLISH_OLD in text:
            text = text.replace(SHOULD_PUBLISH_OLD, SHOULD_PUBLISH_NEW, 1)
            changed = True
        if FILE_NAME_OLD in text:
            text = text.replace(FILE_NAME_OLD, FILE_NAME_NEW, 1)
            changed = True
    if LEGACY_MARKER in text:
        text = text.replace(LEGACY_MARKER, MARKER)
        changed = True

    class_marker = "    private static final class Api29Downloads {"
    if class_marker in text:
        api29_start = text.index(class_marker)
        main_class = text[:api29_start].replace(OLD_DOWNLOADS_URI, NEW_DOWNLOADS_URI)
        if main_class != text[:api29_start]:
            changed = True
        text = main_class + text[api29_start:]
    else:
        if OLD_DOWNLOADS_URI in text:
            text = text.replace(OLD_DOWNLOADS_URI, NEW_DOWNLOADS_URI)
            changed = True
        nested_anchor = "    @NativeMethods\n    interface Natives {"
        if nested_anchor not in text:
            raise SystemExit(f"API 29 nested-class anchor not found in {path}")
        text = text.replace(nested_anchor, NESTED_API_CLASS + nested_anchor, 1)
        changed = True

    class_marker = "    private static final class Api29Downloads {"
    api29_start = text.index(class_marker)
    outer_class_references = [
        line.strip()
        for line in text[:api29_start].splitlines()
        if "android.provider.MediaStore.Downloads" in line
    ]
    isolated_references = [
        line.strip()
        for line in text[api29_start:].splitlines()
        if "android.provider.MediaStore.Downloads" in line
    ]
    if outer_class_references or isolated_references != [
        "return android.provider.MediaStore.Downloads.EXTERNAL_CONTENT_URI;"
    ]:
        raise SystemExit(
            f"MediaStore.Downloads references are not isolated in {path}: "
            f"outer={outer_class_references}, isolated={isolated_references}"
        )
    if "if (android.os.Build.VERSION.SDK_INT < android.os.Build.VERSION_CODES.Q) return false;" not in text:
        raise SystemExit(f"Android 9 publish guard missing in {path}")
    if "return getFileUriForFileName(fileName) != null;" not in text:
        raise SystemExit(f"Android 9 file-name query missing in {path}")

    if changed:
        path.write_text(text, encoding="utf-8")
    print(f"DOWNLOAD_API28_{'PATCHED' if changed else 'ALREADY_PATCHED'} {path}")
    return changed


if __name__ == "__main__":
    patch(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
