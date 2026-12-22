<div align="center">

# Helium Browser for Android

**A Chromium-based Android browser with desktop-style extension support.**

[Releases](https://github.com/dandelions/android-titanium-browser/releases) · [中文文档](README.zh-CN.md) · [Build guide](BUILDING.zh-CN.md) · [Issues](https://github.com/dandelions/android-titanium-browser/issues)

[![GitHub Releases](https://img.shields.io/github/v/release/dandelions/android-titanium-browser?logo=github&label=release)](https://github.com/dandelions/android-titanium-browser/releases)
[![Downloads](https://img.shields.io/github/downloads/dandelions/android-titanium-browser/total?logo=github&label=downloads)](https://github.com/dandelions/android-titanium-browser/releases)
[![Build](https://img.shields.io/github/actions/workflow/status/dandelions/android-titanium-browser/build.yml?label=build)](https://github.com/dandelions/android-titanium-browser/actions/workflows/build.yml)
[![License](https://img.shields.io/badge/license-GPLv2-blue.svg)](LICENSE)

</div>

Helium Browser for Android is an experimental Chromium-based browser built on [Vanadium](https://github.com/GrapheneOS/Vanadium), with additional browser integration and extension-oriented UI changes. It supports Chrome extensions, local CRX/ZIP installation, unpacked extension development, Chromium debug pages, privacy controls, and docked developer tools.

> [!WARNING]
> Builds are experimental. Test an APK on a spare device before using it as your primary browser. The `old-android` and `old-version` branches target **Android 9 (API 28)** compatibility and are kept separate from the modern `main` and `lemur-style-app-menu` branches.

## Contents

- [Highlights](#highlights)
- [Use the browser](#use-the-browser)
- [Branch layout](#branch-layout)
- [Build from source](#build-from-source)
- [Project structure](#project-structure)
- [Credits and license](#credits-and-license)

## Highlights

- **Extension support**: install extensions from the Chrome Web Store, Opera Add-ons, Microsoft Edge Add-ons, or local CRX and ZIP files.
- **Extension development**: load an unpacked extension through `chrome://extensions` with Developer mode enabled.
- **Desktop-style workflow**: pin extension actions, open extension popups and options pages, and manage extension permissions from the browser UI.
- **Privacy controls**: configure WebRTC IP handling and use Chromium's privacy and security settings.
- **Developer tools**: access `chrome://flags`, `chrome://chrome-urls`, and `chrome://extensions`; developer tools can be used from the browser window.
- **Android 9 compatibility branch**: the `old-android` branch contains branch-specific compatibility work for Android 9 (API 28), including older car head-unit environments.
- **Diagnostics**: compatible builds collect startup, application, warning/error, Java crash, and native crash information in the app's external files directory.

## Use the browser

### Download and install

Download the APK that matches your device ABI from [GitHub Releases](https://github.com/dandelions/android-titanium-browser/releases). ARM64 devices normally use `arm64-v8a`; older 32-bit ARM devices use `armeabi-v7a` when that artifact is published.

To install an APK with Android Debug Bridge (ADB):

```bash
adb install -r path/to/helium-browser.apk
```

The release filename includes the Chromium version, branch tag, and ABI. Do not install an `old-android` APK on a modern branch by guessing from the filename; choose the artifact built for the branch and device you are testing.

### Install an extension

You can install extensions from:

- [Chrome Web Store](https://chromewebstore.google.com/)
- [Opera Add-ons](https://addons.opera.com/)
- [Microsoft Edge Add-ons](https://microsoftedge.microsoft.com/addons/)
- A local CRX or ZIP file through the built-in [Titanium Extension for Android](https://github.com/jqssun/android-titanium-extension)

For local installation, open the built-in extension's options page, choose the local extension file, and grant the Android file picker access when prompted. Extension files downloaded from outside an extension store should be reviewed before installation.

To test an unpacked extension:

1. Open `chrome://extensions`.
2. Turn on **Developer mode**.
3. Choose **Load unpacked**.
4. Select the directory containing `manifest.json` in the Android file picker.
5. Reload the extension after changing its files.

### Open extension popups and options

Open the extensions menu, select the menu button next to an extension, and pin the extension to the toolbar when you need its popup frequently. An extension's options page can be opened from its details or menu entry when the extension provides one.

To allow an extension in Incognito mode, open **Manage extensions**, select the extension, open **Details**, and enable **Allow in Incognito**.

Manifest V2 extensions remain supported by the current project configuration. For example, [uBlock Origin](https://chromewebstore.google.com/detail/ublock-origin/cjpalhdlnbpafiamejdnhcphjbkeiagm) can be installed from the Chrome Web Store.

### Debug and privacy pages

| Page | Purpose |
| --- | --- |
| `chrome://extensions` | Install, inspect, reload, and manage extensions |
| `chrome://flags` | Try Chromium experiments |
| `chrome://chrome-urls` | List internal browser pages |

To change the WebRTC IP policy, open **Menu → Settings → Privacy and security → WebRTC IP handling policy**. If a service has trouble with the default privacy policy, try **Default public interface only** or **Default**.

## Branch layout

The repository keeps the modern browser and Android 9 compatibility work in separate branches. A patch intended for one group must not be copied to the other group without an explicit compatibility decision.

| Branch | Purpose | Output tag |
| --- | --- | --- |
| `main` | Modern Android baseline | `VERSION-ABI.apk` |
| `lemur-style-app-menu` | Modern baseline with the Lemur-style app menu | `VERSION-lemur-style-app-menu-ABI.apk` |
| `old-android` | Android 9 (API 28) compatibility branch; active car head-unit work | `VERSION-old-android-ABI.apk` |
| `old-version` | Android 9 (API 28) compatibility branch kept for the older branch line | `VERSION-old-version-ABI.apk` |

The current Chromium baseline is `157.0.8103.38`. Always check the target branch and the version in `vanadium/args.gn` before building. The branch-specific patch scripts decide whether an Android 9 compatibility patch is allowed to run.

## Build from source

The complete Chinese guide covers environment preparation, full and incremental builds, proxy configuration, signing, release output, and diagnostic logs:

**[Read the detailed Chinese build guide: `BUILDING.zh-CN.md`](BUILDING.zh-CN.md)**

### Requirements

- A recent Ubuntu or Debian-based Linux system; Ubuntu 24.04 is the documented environment.
- At least 16 CPU cores, 32 GB RAM, and 150 GB free disk space are recommended for a fresh Chromium build.
- Git, Python 3, Java 17, Android build tools, and permission to install missing system packages.
- Network access to Chromium, GitHub, Google Storage, and other dependency hosts. Set `BUILD_PROXY` when a proxy is required.

### First build

Clone the repository with submodules, select the branch you want to build, and run the build script from the repository root:

```bash
git clone --recursive https://github.com/dandelions/android-titanium-browser.git
cd android-titanium-browser
git submodule update --init --recursive

git checkout old-android

BUILD_PROXY=http://192.168.2.1:37896 \
BUILD_ARM=0 \
BUILD_ARM64=1 \
BUILD_AAB=0 \
NINJA_JOBS=14 \
./build.sh
```

A full build prepares Chromium, applies the selected branch's downstream patches, generates GN output, builds the APK, and signs it with a local test key when no signing configuration is provided. Build artifacts are written under `chromium/src/out/release/`.

### Incremental build

After a successful full build, verify that the checked-out Chromium version matches the version requested by `vanadium/args.gn`:

```bash
grep android_default_version_name vanadium/args.gn
awk -F= '/^(MAJOR|MINOR|BUILD|PATCH)=/ { value[$1] = $2 } END { print value["MAJOR"] "." value["MINOR"] "." value["BUILD"] "." value["PATCH"] }' \
  chromium/src/chrome/VERSION
```

Apply new downstream changes to the existing Chromium source, then build in fast mode:

```bash
./hotfix_existing_src.sh chromium/src

FAST_LOCAL_BUILD=1 \
BUILD_PROXY=http://192.168.2.1:37896 \
BUILD_ARM=0 \
BUILD_ARM64=1 \
BUILD_AAB=0 \
NINJA_JOBS=14 \
./build.sh
```

Use a full build after a Chromium or Vanadium version change, or whenever the two version checks do not match. Fast mode intentionally skips source preparation and the normal patch phase.

### GitHub Actions

The [Build workflow](.github/workflows/build.yml) can build the project on a GitHub-hosted or self-hosted runner. Open **Actions → Build Android APK → Run workflow**, select the runner and ABI targets, and optionally publish a release. For a private signing key, provide the Base64 values expected by the workflow; otherwise the workflow generates a test signing key for the build.

## Project structure

```mermaid
flowchart LR
    C[Chromium] --> V[Vanadium submodule]
    C --> H[Helium repository scripts]
    V --> P[Vanadium patches]
    H --> B[Branch-gated patches]
    H --> G[args.gn and build.sh]
    P --> O[Chromium output]
    B --> O
    G --> O
    O --> A[Signed APK or AAB]
```

- `build.sh`: prepares sources, selects ABI outputs, builds, signs, and audits artifacts.
- `patch.sh`: applies the normal downstream patch set during a full build.
- `hotfix_existing_src.sh`: applies downstream changes to an already prepared Chromium tree.
- `patch_old_android_*.py`: Android 9 (API 28) compatibility patches, guarded by branch and compatibility variables.
- `extensions/`: bundles and stages the built-in Titanium extension.
- `release.sh`: selects current branch artifacts, creates checksums, and uploads a GitHub Release with GitHub CLI.
- `BUILDING.zh-CN.md`: the extended Chinese build and troubleshooting reference.

## Diagnostics

Old Android builds write logs to the first writable location among the app's external files directory and the `Download/HeliumLogs` fallback. Common files include:

- `helium_boot.log`: startup context and log collector status
- `startup-logcat.txt`: startup logcat capture
- `application-logcat.txt`: application UID logcat capture
- `warning-error-logcat.txt`: warning and error entries
- `crash_log.txt`: uncaught Java exceptions
- `native-crash.txt`: native crash context and backtrace
- `logcat-error.txt`: log collection errors

See the [Chinese build guide](BUILDING.zh-CN.md#7-启动闪退日志) for the exact paths, diagnostic switches, and ADB capture command.

## Credits and license

This project uses and builds on work from [Vanadium](https://github.com/GrapheneOS/Vanadium), [GrapheneOS](https://grapheneos.org), [Helium](https://github.com/imputnet/helium), [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium), Chromium, and their contributors. Please read the upstream licenses and notices included in the repository.

This project is distributed under the [GNU General Public License, version 2](LICENSE).

<div align="center">

[English](README.md) · [中文](README.zh-CN.md)

</div>
