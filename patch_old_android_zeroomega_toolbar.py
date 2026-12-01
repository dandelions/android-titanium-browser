#!/usr/bin/env python3
"""Show ZeroOmega's PAC status action in the old-android toolbar."""

from pathlib import Path
import sys


MODEL_PATH = Path("chrome/browser/ui/toolbar/toolbar_actions_model.cc")
EXTENSIONS_COORDINATOR = Path(
    "chrome/browser/ui/android/toolbar/java/src/org/chromium/chrome/browser/toolbar/extensions/"
    "ExtensionsToolbarCoordinatorImpl.java"
)
EXTENSION_ID = "hajncedpjcplegoofakinfikikjngdop"
OLD_PIN_DEFAULT = "  const bool is_pinned_by_feature = false;\n"
VANILLA_PIN_DEFAULT = """  const bool is_pinned_by_feature =
      pin_mode == extensions::ManagedToolbarPinMode::kNotSet &&
      !is_enterprise_extension && !is_installed_from_sync &&
      is_feature_enabled && is_toggle_on;
"""
V158_PIN_DEFAULT = """  const bool is_pinned_by_feature =
      pin_mode == extensions::ManagedToolbarPinMode::kNotSet &&
      !is_enterprise_extension && !is_installed_from_sync &&
      !is_installed_by_default && is_feature_enabled && is_toggle_on;
"""
NEW_PIN_DEFAULT = f"""  const bool is_pinned_by_feature =
      extension->id() == \"{EXTENSION_ID}\" &&
      pin_mode == extensions::ManagedToolbarPinMode::kNotSet &&
      !is_enterprise_extension && !is_installed_from_sync;
"""
OLD_INITIALIZE = """  // Set |pinned_action_ids_| directly to avoid notifying observers that they
  // have changed even though they haven't.
  pinned_action_ids_ = GetFilteredPinnedActionIds();
"""
NEW_MIGRATION = f"""  // Helium: migrate an existing ZeroOmega install to the toolbar once. After
  // this marker is stored, the user can explicitly unpin the action.
  constexpr char kZeroOmegaExtensionId[] = \"{EXTENSION_ID}\";
  if (action_ids_.contains(kZeroOmegaExtensionId) &&
      extension_prefs_->WasPinnedByDefault(kZeroOmegaExtensionId) != false) {{
    auto stored_pinned_actions = extension_prefs_->GetPinnedExtensions();
    if (!std::ranges::contains(stored_pinned_actions, kZeroOmegaExtensionId)) {{
      stored_pinned_actions.push_back(kZeroOmegaExtensionId);
      extension_prefs_->SetPinnedExtensions(stored_pinned_actions);
    }}
    extension_prefs_->SetWasPinnedByDefault(kZeroOmegaExtensionId, true);
  }}

"""
SET_PINNED_ACTIONS = """  // Set |pinned_action_ids_| directly to avoid notifying observers that they
  // have changed even though they haven't.
  pinned_action_ids_ = GetFilteredPinnedActionIds();
"""
VISIBILITY_MARKER = "Helium: remember the user's ZeroOmega pin choice."
VISIBILITY_ANCHOR = """  DCHECK(!profile_->IsOffTheRecord())
      << \"Changing action pin state is disallowed in incognito.\";
"""
VISIBILITY_INSERT = VISIBILITY_ANCHOR + f"""  if (action_id == \"{EXTENSION_ID}\") {{
    // Helium: remember the user's ZeroOmega pin choice.
    extension_prefs_->SetWasPinnedByDefault(action_id, is_now_visible);
  }}
"""
NEW_INITIALIZE = NEW_MIGRATION + SET_PINNED_ACTIONS
CURRENT_REPEAT_MIGRATION = f"""  // Helium: migrate an existing ZeroOmega install to the toolbar once so its
  // PAC profile status remains visible. A later explicit user unpin is preserved.
  constexpr char kZeroOmegaExtensionId[] = \"{EXTENSION_ID}\";
  if (action_ids_.contains(kZeroOmegaExtensionId)) {{
    auto stored_pinned_actions = extension_prefs_->GetPinnedExtensions();
    if (!std::ranges::contains(stored_pinned_actions, kZeroOmegaExtensionId)) {{
      stored_pinned_actions.push_back(kZeroOmegaExtensionId);
      extension_prefs_->SetPinnedExtensions(stored_pinned_actions);
    }}
    if (extension_prefs_->WasPinnedByDefault(kZeroOmegaExtensionId) != true) {{
      extension_prefs_->SetWasPinnedByDefault(kZeroOmegaExtensionId, true);
    }}
  }}

"""


def patch_model(path: Path) -> bool:
    if not path.is_file():
        raise SystemExit(f"Toolbar actions model not found: {path}")

    text = path.read_text(encoding="utf-8")
    original = text

    old_zeroomega_initialize = f'''  // Helium: migrate an existing ZeroOmega install to the toolbar once so its
  // PAC profile status remains visible. A later explicit user unpin is preserved.
  constexpr char kZeroOmegaExtensionId[] = \"{EXTENSION_ID}\";
  if (action_ids_.contains(kZeroOmegaExtensionId) &&
      extension_prefs_->WasPinnedByDefault(kZeroOmegaExtensionId) != true) {{
    auto stored_pinned_actions = extension_prefs_->GetPinnedExtensions();
    if (!std::ranges::contains(stored_pinned_actions, kZeroOmegaExtensionId)) {{
      stored_pinned_actions.push_back(kZeroOmegaExtensionId);
      extension_prefs_->SetPinnedExtensions(stored_pinned_actions);
    }}
    extension_prefs_->SetWasPinnedByDefault(kZeroOmegaExtensionId, true);
  }}

'''
    if old_zeroomega_initialize in text:
        text = text.replace(old_zeroomega_initialize, NEW_MIGRATION, 1)
    elif CURRENT_REPEAT_MIGRATION in text:
        text = text.replace(CURRENT_REPEAT_MIGRATION, NEW_MIGRATION, 1)
    elif "Helium: migrate an existing ZeroOmega install" not in text:
        if OLD_INITIALIZE not in text:
            raise SystemExit(f"Toolbar initialization anchor not found in {path}")
        text = text.replace(OLD_INITIALIZE, NEW_INITIALIZE, 1)

    if VISIBILITY_MARKER not in text and VISIBILITY_ANCHOR in text:
        text = text.replace(VISIBILITY_ANCHOR, VISIBILITY_INSERT, 1)

    if f'extension->id() == "{EXTENSION_ID}"' not in text:
        if OLD_PIN_DEFAULT in text:
            text = text.replace(OLD_PIN_DEFAULT, NEW_PIN_DEFAULT, 1)
        elif VANILLA_PIN_DEFAULT in text:
            text = text.replace(VANILLA_PIN_DEFAULT, NEW_PIN_DEFAULT, 1)
        elif V158_PIN_DEFAULT in text:
            text = text.replace(V158_PIN_DEFAULT, NEW_PIN_DEFAULT, 1)
        else:
            raise SystemExit(f"Toolbar pin-default anchor not found in {path}")

    if text != original:
        path.write_text(text, encoding="utf-8")
        return True
    return False


def patch_coordinator(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    marker = "Helium: keep pinned ZeroOmega visible when the bridge reports no all-actions list."
    if marker in text:
        return False
    old = """        String[] all = mExtensionsToolbarBridge.getAllActionIds();
        if (all == null || all.length == 0) {
            return new String[0];
        }
"""
    new = """        String[] all = mExtensionsToolbarBridge.getAllActionIds();
        if (all == null) {
            all = new String[0];
        }
        // Helium: keep pinned ZeroOmega visible when the bridge reports no all-actions list.
"""
    if old not in text:
        raise SystemExit(f"Extension coordinator action-list anchor not found in {path}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    return True


def patch_source_tree(src_dir: Path) -> bool:
    return patch_model(src_dir / MODEL_PATH) or patch_coordinator(src_dir / EXTENSIONS_COORDINATOR)


if __name__ == "__main__":
    source_root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    changed = patch_source_tree(source_root)
    print("Enabled ZeroOmega toolbar status" if changed else "ZeroOmega toolbar status already enabled")
