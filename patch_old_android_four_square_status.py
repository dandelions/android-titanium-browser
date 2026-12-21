#!/usr/bin/env python3
"""Show extension action status text in old-android's four-square sheet."""

from pathlib import Path
import re
import sys


PROPERTIES = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/extensions/"
    "ExtensionsMenuItemProperties.java"
)
MEDIATOR = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/extensions/"
    "ExtensionsMenuMediator.java"
)
VIEW_BINDER = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/extensions/"
    "ExtensionsMenuItemViewBinder.java"
)
LAYOUT = Path("chrome/browser/ui/android/extensions/java/res/layout/extensions_menu_item.xml")
MARKER = "Helium: display extension action status in the four-square sheet."

STATUS_PROPERTY = """    public static final WritableObjectPropertyKey<String> STATUS_TEXT =
            new WritableObjectPropertyKey<>();
"""
STATUS_BINDER = """        } else if (key == ExtensionsMenuItemProperties.STATUS_TEXT) {
            TextView statusView = view.findViewById(R.id.extensions_menu_item_status);
            String status = model.get(ExtensionsMenuItemProperties.STATUS_TEXT);
            statusView.setText(status);
            statusView.setVisibility(status == null || status.isEmpty() ? View.GONE : View.VISIBLE);
"""
STATUS_LAYOUT = """            <LinearLayout
                android:layout_width="0dp"
                android:layout_height="wrap_content"
                android:layout_marginStart="16dp"
                android:layout_marginEnd="8dp"
                android:orientation="vertical"
                app:layout_constraintEnd_toEndOf="parent"
                app:layout_constraintStart_toEndOf="@id/extensions_menu_item_icon"
                app:layout_constraintTop_toTopOf="parent"
                app:layout_constraintBottom_toBottomOf="parent">

                <TextView
                    android:id="@+id/extensions_menu_item_title"
                    android:textAppearance="@style/TextAppearance.TextMedium.Primary"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content" />

                <TextView
                    android:id="@+id/extensions_menu_item_status"
                    android:textAppearance="@style/TextAppearance.TextSmall.Secondary"
                    android:layout_width="match_parent"
                    android:layout_height="wrap_content"
                    android:maxLines="1"
                    android:ellipsize="end" />
            </LinearLayout>"""


def patch_properties(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if "STATUS_TEXT" in text:
        return False
    title = "    public static final WritableObjectPropertyKey<String> TITLE = new WritableObjectPropertyKey<>();\n"
    all_keys = "                TITLE,\n                CONTEXT_MENU_BUTTON_ACCESSIBLE_NAME,"
    if title not in text or all_keys not in text:
        raise RuntimeError(f"Extension property anchors not found in {path}")
    text = text.replace(title, title + "\n" + STATUS_PROPERTY, 1)
    text = text.replace(
        all_keys,
        "                TITLE,\n                STATUS_TEXT,\n                CONTEXT_MENU_BUTTON_ACCESSIBLE_NAME,",
        1,
    )
    path.write_text(text, encoding="utf-8")
    return True


def patch_mediator(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if "ExtensionsMenuItemProperties.STATUS_TEXT" in text:
        return False
    anchor = "        itemModel.set(ExtensionsMenuItemProperties.TITLE, itemState.actionButton.text);\n"
    if anchor not in text:
        raise RuntimeError(f"Extension menu title binding anchor not found in {path}")
    path.write_text(
        text.replace(
            anchor,
            anchor + "        itemModel.set(ExtensionsMenuItemProperties.STATUS_TEXT, "
            "itemState.actionButton.tooltipText);\n",
            1,
        ),
        encoding="utf-8",
    )
    return True


def patch_view_binder(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if "key == ExtensionsMenuItemProperties.STATUS_TEXT" in text:
        return False
    anchor = "        } else if (key == ExtensionsMenuItemProperties.ICON) {"
    if anchor not in text:
        raise RuntimeError(f"Extension menu icon binder anchor not found in {path}")
    path.write_text(text.replace(anchor, STATUS_BINDER + anchor, 1), encoding="utf-8")
    return True


def patch_layout(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if "extensions_menu_item_status" in text:
        return False
    pattern = re.compile(
        r'''(?ms)^            <TextView\n'''
        r'''                android:id="@\+id/extensions_menu_item_title".*?'''
        r'''^                app:layout_constraintHorizontal_bias="0\.0" />'''
    )
    text, count = pattern.subn(STATUS_LAYOUT, text, count=1)
    if count != 1:
        raise RuntimeError(f"Extension menu title layout anchor not found in {path}")
    path.write_text(text, encoding="utf-8")
    return True


def patch_source_tree(root: Path) -> bool:
    paths = [root / relative for relative in (PROPERTIES, MEDIATOR, VIEW_BINDER, LAYOUT)]
    missing = [path for path in paths if not path.is_file()]
    if missing:
        raise FileNotFoundError(", ".join(str(path) for path in missing))
    changed = (
        patch_properties(root / PROPERTIES)
        | patch_mediator(root / MEDIATOR)
        | patch_view_binder(root / VIEW_BINDER)
        | patch_layout(root / LAYOUT)
    )
    print(f"{MARKER} {'patched' if changed else 'already active'}")
    return changed


if __name__ == "__main__":
    try:
        patch_source_tree(Path(sys.argv[1] if len(sys.argv) > 1 else "."))
    except (FileNotFoundError, RuntimeError, OSError) as error:
        print(f"[patch_old_android_four_square_status] {error}", file=sys.stderr)
        raise SystemExit(1)
