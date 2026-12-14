#!/usr/bin/env python3
"""Avoid creating fallback WebContents for broken background tab states on old-android."""

from pathlib import Path
import re
import sys

TARGET = Path(
    "chrome/android/java/src/org/chromium/chrome/browser/tabmodel/TabPersistentStoreImpl.java"
)
MARKER = "Helium: skip background TabState restore during old-android startup."
BACKGROUND_RESTORE_MARKER = "Helium: skip remaining background WebContents on old-android startup."
BACKGROUND_RESTORE_ANCHOR = """    private void restoreRemainingBackgroundTabs() {
"""
BACKGROUND_RESTORE_REPLACEMENT = """    private void restoreRemainingBackgroundTabs() {
        // Helium: skip remaining background WebContents on old-android startup.
        // Android 9 single-process mode cannot safely create these tabs after the first frame.
        mRemainingBackgroundTabIds = Collections.emptySet();
    }
"""
BACKGROUND_RESTORE_STALE_BLOCK = """    private void restoreRemainingBackgroundTabs() {
        // Helium: skip remaining background WebContents on old-android startup.
        // Android 9 single-process mode cannot safely create these tabs after the first frame.
        mRemainingBackgroundTabIds = Collections.emptySet();
        return;
        List<Tab> remainingTabs =
                BackgroundTabRestorationHelper.restoreRemainingBackgroundTabs(
                        mOrchestratorType,
                        mTabModelSelector,
                        mRemainingBackgroundTabIds,
                        mIsAuthoritative);
        for (Tab tab : remainingTabs) {
            mSeenTabIds.add(tab.getId());
        }
        mRemainingBackgroundTabIds = Collections.emptySet();
    }
"""
ANCHOR = """        TabModel model = mTabModelSelector.getModel(isIncognito);
"""
INSERT = """        if (!setAsActive
                && mLoadInProgress
                && !tabToRestore.fromMerge
                && !isTabReparenting(tabToRestore.id, isIncognito)) {
            // Helium: skip background TabState restore during old-android startup.
            // Creating several background WebContents in single-process Android 9 can crash the
            // browser after the active tab has already produced its first frame.
            Log.w(TAG, "Skipping startup background TabState: id=" + tabToRestore.id);
            return;
        }

"""


def patch_source_tree(src_dir: Path) -> bool:
    path = src_dir / TARGET
    if not path.is_file():
        raise SystemExit(f"TabPersistentStoreImpl not found: {path}")
    text = path.read_text(encoding="utf-8")
    changed = False
    method_start = text.find("    private void restoreRemainingBackgroundTabs() {")
    if method_start >= 0:
        next_method = re.search(r"\n    (?:private|protected|public|@Override) [^\n]+\{", text[method_start + 1 :])
        if next_method:
            method_end = method_start + 1 + next_method.start() + 1
            current_method = text[method_start:method_end]
            if "mRemainingBackgroundTabIds = Collections.emptySet();" in current_method and current_method != BACKGROUND_RESTORE_REPLACEMENT:
                text = text[:method_start] + BACKGROUND_RESTORE_REPLACEMENT + text[method_end:]
                changed = True
    if BACKGROUND_RESTORE_STALE_BLOCK in text:
        text = text.replace(
            BACKGROUND_RESTORE_STALE_BLOCK, BACKGROUND_RESTORE_REPLACEMENT, 1
        )
        changed = True
    elif BACKGROUND_RESTORE_MARKER not in text:
        if text.count(BACKGROUND_RESTORE_ANCHOR) != 1:
            raise SystemExit(
                f"Remaining background restore anchor not found exactly once: {path}"
            )
        text = text.replace(
            BACKGROUND_RESTORE_ANCHOR, BACKGROUND_RESTORE_REPLACEMENT, 1
        )
        changed = True
    if MARKER not in text and text.count(ANCHOR) != 1:
        raise SystemExit(f"Tab restore model anchor not found exactly once: {path}")
    if MARKER not in text:
        text = text.replace(ANCHOR, INSERT + ANCHOR, 1)
        changed = True
    if changed:
        path.write_text(text, encoding="utf-8")
    return changed


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    changed = patch_source_tree(root)
    print("Added old-android safe background TabState restore" if changed else "Old-android background TabState restore already protected")
