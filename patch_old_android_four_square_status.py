#!/usr/bin/env python3
from pathlib import Path
import re
import sys


def patch(root: Path) -> bool:
    props = root / 'chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/extensions/ExtensionsMenuItemProperties.java'
    mediator = root / 'chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/extensions/ExtensionsMenuMediator.java'
    binder = root / 'chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/extensions/ExtensionsMenuItemViewBinder.java'
    layout = root / 'chrome/browser/ui/android/extensions/java/res/layout/extensions_menu_item.xml'
    changed = False
    text = props.read_text()
    if 'STATUS_TEXT' not in text:
        text = text.replace('    public static final WritableObjectPropertyKey<String> TITLE = new WritableObjectPropertyKey<>();\n', '    public static final WritableObjectPropertyKey<String> TITLE = new WritableObjectPropertyKey<>();\n\n    public static final WritableObjectPropertyKey<String> STATUS_TEXT = new WritableObjectPropertyKey<>();\n', 1)
        text = text.replace('                TITLE,\n                CONTEXT_MENU_BUTTON_ACCESSIBLE_NAME,', '                TITLE,\n                STATUS_TEXT,\n                CONTEXT_MENU_BUTTON_ACCESSIBLE_NAME,', 1)
        props.write_text(text)
        changed = True
    text = mediator.read_text()
    if 'ExtensionsMenuItemProperties.STATUS_TEXT' not in text:
        text = text.replace('        itemModel.set(ExtensionsMenuItemProperties.TITLE, itemState.actionButton.text);\n        itemModel.set(ExtensionsMenuItemProperties.ICON, itemState.actionButton.icon);', '        itemModel.set(ExtensionsMenuItemProperties.TITLE, itemState.actionButton.text);\n        itemModel.set(ExtensionsMenuItemProperties.STATUS_TEXT, itemState.actionButton.tooltipText);\n        itemModel.set(ExtensionsMenuItemProperties.ICON, itemState.actionButton.icon);', 1)
        mediator.write_text(text)
        changed = True
    text = binder.read_text()
    if 'key == ExtensionsMenuItemProperties.STATUS_TEXT' not in text:
        text = text.replace('        } else if (key == ExtensionsMenuItemProperties.ICON) {', '        } else if (key == ExtensionsMenuItemProperties.STATUS_TEXT) {\n            TextView statusView = view.findViewById(R.id.extensions_menu_item_status);\n            String status = model.get(ExtensionsMenuItemProperties.STATUS_TEXT);\n            statusView.setText(status);\n            statusView.setVisibility(status == null || status.isEmpty() ? View.GONE : View.VISIBLE);\n        } else if (key == ExtensionsMenuItemProperties.ICON) {', 1)
        binder.write_text(text)
        changed = True
    text = layout.read_text()
    if 'extensions_menu_item_status' not in text:
        pattern = re.compile(r'''(?ms)^            <TextView\n                android:id=@+id/extensions_menu_item_title.*?^                app:layout_constraintHorizontal_bias=0.0 />''')
        replacement = '''            <LinearLayout
                android:layout_width=0dp
                android:layout_height=wrap_content
                android:layout_marginStart=16dp
                android:layout_marginEnd=8dp
                android:orientation=vertical
                app:layout_constraintEnd_toEndOf=parent
                app:layout_constraintStart_toEndOf=@id/extensions_menu_item_icon
                app:layout_constraintTop_toTopOf=parent
                app:layout_constraintBottom_toBottomOf=parent>

                <TextView
                    android:id=@+id/extensions_menu_item_title
                    android:textAppearance=@style/TextAppearance.TextMedium.Primary
                    android:layout_width=match_parent
                    android:layout_height=wrap_content />

                <TextView
                    android:id=@+id/extensions_menu_item_status
                    android:textAppearance=@style/TextAppearance.TextSmall.Secondary
                    android:layout_width=match_parent
                    android:layout_height=wrap_content
                    android:maxLines=1
                    android:ellipsize=end />
            </LinearLayout>'''
        text, count = pattern.subn(replacement, text, count=1)
        if count != 1:
            raise RuntimeError(f'extension title layout anchor missing: {layout}')
        layout.write_text(text)
        changed = True
    return changed


if __name__ == '__main__':
    root = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
    if patch(root):
        print('Patched old-android four-square extension status item')
