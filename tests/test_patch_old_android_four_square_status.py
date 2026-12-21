import tempfile
import unittest
from pathlib import Path

import patch_old_android_four_square_status as patch


class OldAndroidFourSquareStatusTest(unittest.TestCase):
    def test_binds_action_tooltip_to_status_text(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            props = root / patch.PROPERTIES
            mediator = root / patch.MEDIATOR
            binder = root / patch.VIEW_BINDER
            layout = root / patch.LAYOUT
            for path in (props, mediator, binder, layout):
                path.parent.mkdir(parents=True, exist_ok=True)

            props.write_text(
                """    public static final WritableObjectPropertyKey<String> TITLE = new WritableObjectPropertyKey<>();
                TITLE,
                CONTEXT_MENU_BUTTON_ACCESSIBLE_NAME,
""",
                encoding="utf-8",
            )
            mediator.write_text(
                "        itemModel.set(ExtensionsMenuItemProperties.TITLE, itemState.actionButton.text);\n",
                encoding="utf-8",
            )
            binder.write_text(
                "        } else if (key == ExtensionsMenuItemProperties.ICON) {\n",
                encoding="utf-8",
            )
            layout.write_text(
                """            <TextView
                android:id="@+id/extensions_menu_item_title"
                android:textAppearance="@style/TextAppearance.TextMedium.Primary"
                android:layout_width="0dp"
                android:layout_height="wrap_content"
                android:layout_marginStart="16dp"
                android:layout_marginEnd="8dp"
                app:layout_constraintEnd_toEndOf="parent"
                app:layout_constraintStart_toEndOf="@id/extensions_menu_item_icon"
                app:layout_constraintTop_toTopOf="parent"
                app:layout_constraintBottom_toBottomOf="parent"
                app:layout_constraintHorizontal_bias="0.0" />
""",
                encoding="utf-8",
            )

            self.assertTrue(patch.patch_source_tree(root))
            self.assertIn("STATUS_TEXT", props.read_text(encoding="utf-8"))
            self.assertIn("actionButton.tooltipText", mediator.read_text(encoding="utf-8"))
            self.assertIn("extensions_menu_item_status", binder.read_text(encoding="utf-8"))
            self.assertIn("extensions_menu_item_status", layout.read_text(encoding="utf-8"))
            self.assertFalse(patch.patch_source_tree(root))


if __name__ == "__main__":
    unittest.main()
