# Helium Browser for Android

[![GitHub](https://img.shields.io/github/downloads/jqssun/android-helium-browser/total?label=GitHub&logo=GitHub)](https://github.com/jqssun/android-helium-browser/releases)
[![license](https://img.shields.io/badge/License-GPLv2-blue.svg)](https://github.com/jqssun/android-helium-browser/blob/main/LICENSE)
[![build](https://img.shields.io/github/actions/workflow/status/jqssun/android-helium-browser/build.yml)](https://github.com/jqssun/android-helium-browser/actions/workflows/build.yml)
[![release](https://img.shields.io/github/v/release/jqssun/android-helium-browser)](https://github.com/jqssun/android-helium-browser/releases)

An experimental Chromium-based web browser for Android with extensions support, based on
- [Vanadium](https://github.com/GrapheneOS/Vanadium) by [GrapheneOS](https://github.com/GrapheneOS)
- [Helium](https://github.com/imputnet/helium) by [imput](https://github.com/imputnet) (future patches pending GPLv2 compatibility)

[<img height="48" alt="Get it on GitHub" src="https://jqssun.github.io/images/badges/github.svg">](https://github.com/jqssun/android-helium-browser/releases/latest)

<img alt="Helium Browser for Android" src="fastlane/metadata/android/en-US/images/phoneScreenshots/1.png" />


## 项目概览 / Project Overview

**中文**：Helium Browser for Android 是一个基于 Chromium 和 Vanadium 的 Android 浏览器，支持 Chrome 扩展、CRX/ZIP 安装、未打包扩展调试、隐私设置和开发者工具。项目提供现代 Android 版本，也维护 Android 9（API 28）车机适配版本。

**English**: Helium Browser for Android is a Chromium- and Vanadium-based Android browser with support for Chrome extensions, CRX/ZIP installation, unpacked extension debugging, privacy settings, and developer tools. The project provides modern Android builds and an Android 9 (API 28) car head-unit adaptation.

### 主要功能 / Key Features

- **扩展支持 / Extension support**：支持 Chrome Web Store、Opera Add-ons、Microsoft Edge Add-ons，以及本地 CRX/ZIP 和未打包扩展。
- **扩展管理 / Extension management**：支持扩展固定、弹出窗口、扩展选项页面、隐身模式和内置 Helium Extension for Android。
- **隐私与调试 / Privacy and debugging**：提供 WebRTC IP 处理策略、`chrome://flags`、`chrome://extensions`、`chrome://chrome-urls` 和停靠式开发者工具。
- **车机适配 / Car head-unit support**：`old-version` 分支针对 Android 9（API 28）车机环境维护工具栏、标签栏和地址栏布局。
- **底部地址栏 / Bottom address bar**：车机版本为网页内容预留底部工具栏空间，避免页面被底部地址栏遮挡，并保持顶部/底部地址栏切换行为一致。

### 分支说明 / Branches

| 分支 / Branch | 用途 / Purpose |
| --- | --- |
| `main` | **中文**：现代 Android 基线版本。**English**: Modern Android baseline with the standard Helium interface. |
| `lemur-style-app-menu` | **中文**：现代 Android 基线和 Lemur 风格应用菜单。**English**: Modern Android baseline with the Lemur-style application menu. |
| `old-version` | **中文**：Android 9（API 28）车机适配版本，包含 old-android 工具栏、标签栏和底部地址栏修复。**English**: Android 9 (API 28) car head-unit adaptation with old-android toolbar, tab-strip, and bottom address-bar fixes. |

三个分支使用独立的补丁链。`old-version` 的车机适配改动保持在该分支，不会自动合并到现代 `main` 或 `lemur-style-app-menu`。

The three branches use separate patch chains. Car head-unit changes in `old-version` remain on that branch and are not automatically merged into the modern `main` or `lemur-style-app-menu` branches.

### 当前版本与发布 / Current Version and Releases

- **当前 Chromium/Vanadium 基线 / Current Chromium/Vanadium baseline**：`159.0.8154.107`
- **车机 ARM64 发布包 / Car head-unit ARM64 release**：`159.0.8154.107-old-android-arm64-v8a.apk`
- **发布页面 / Release page**：[v159.0.8154.107](https://github.com/dandelions/android-titanium-browser/releases/tag/v159.0.8154.107)
- **下载入口 / Downloads**：[GitHub Releases](https://github.com/dandelions/android-titanium-browser/releases)

### 构建 / Building

**中文**：完整构建使用 `./build.sh`，ARM64 构建可使用 `BUILD_ARM=0 BUILD_ARM64=1 BUILD_AAB=0`。增量构建必须先确认 Chromium 版本与 `vanadium/args.gn` 一致，并先运行 `./hotfix_existing_src.sh chromium/src` 应用补丁。详细步骤见 [BUILDING.zh-CN.md](BUILDING.zh-CN.md)。

**English**: Full builds use `./build.sh`. For ARM64, use `BUILD_ARM=0 BUILD_ARM64=1 BUILD_AAB=0`. Before an incremental build, verify that the Chromium version matches `vanadium/args.gn`, then run `./hotfix_existing_src.sh chromium/src` to apply downstream patches. See [BUILDING.zh-CN.md](BUILDING.zh-CN.md) for detailed instructions.

## Usage

### Installing Extensions

You can install extensions from the following sources:
- [Chrome Web Store (Recommended)](https://chromewebstore.google.com/)
- [Opera Add-ons](https://addons.opera.com/)
- [Microsoft Edge Add-ons](https://microsoftedge.microsoft.com/addons/)

You can also install from local CRX (or ZIP) file in the options page of the built-in [**Helium Extension for Android**](https://github.com/jqssun/android-titanium-extension).

Additionally, you can load an unpacked extension manually for testing purposes by navigating to [`chrome://extensions`](chrome://extensions). Enable **Developer mode**, select **Load unpacked**, and choose the folder containing the extension in the Storage Access Framework (SAF) picker. It may take a moment for the extension to load.

### Using Extensions

To use [an extension's popup](https://developer.chrome.com/docs/extensions/develop/ui/add-popup), open extensions menu, select the menu button <kbd>⋮</kbd> next to the extension, and choose **Pin to toolbar** from the list. You can then open the popup using the extension's dedicated toolbar icon. 

To run an extension in Incognito (OTR) mode, go to **Manage extensions**, find the extension you want to use in Incognito mode, select **Details**, and turn on **Allow in Incognito**.

Manifest V2 (MV2) extensions are supported. You can install [uBlock Origin from Chrome Web Store](https://chromewebstore.google.com/detail/ublock-origin/cjpalhdlnbpafiamejdnhcphjbkeiagm). For advanced features including external download manager, enhanced dark mode, and additional privacy options, you can use the built-in [**Helium Extension for Android**](https://github.com/jqssun/android-titanium-extension).

### Debug URLs

To view and access the debug URLs, use [`chrome://chrome-urls`](chrome://chrome-urls). For **Experiments**, use [`chrome://flags`](chrome://flags).

### WebRTC IP Policy

Consistent with both Helium and Vanadium, the option is available by selecting the menu button <kbd>⋮</kbd> in the top right corner, then **Settings**, **Privacy and security**, then under **Privacy**, **WebRTC IP handling policy**. If you experience issues with WebRTC due to the IPs being shielded by default (e.g. [Discord Voice](https://discord.com/blog/how-discord-handles-two-and-half-million-concurrent-voice-users-using-webrtc)), you may try to change it to **Default public interface only**, or **Default**.

## Implementation

> [!WARNING]
> All builds are experimental, so unexpected issues may occur. [Helium Browser for Android](#helium-browser-for-android) only attempts to improve security and privacy where possible. For better protection on Android, you should instead use [GrapheneOS](https://grapheneos.org) with [Vanadium](https://vanadium.app), which additionally integrates patches into Android System WebView and provides significant kernel and memory management hardening on the OS level.

```mermaid
---
config:
  layout: dagre
---
flowchart TD
 subgraph s1["Helium"]
        n5["Generic Patches<small><br>patches/series</small>"]
        n6["Name Substitution<small><br>utils/name_substitution.py</small>"]
        n7["Version Patch<small><br>{*version,revision}.txt</small>"]
        n8["Resource Patch<small><br>resources/*resources.txt</small>"]
  end
 subgraph s2["Vanadium"]
        n9["Generic Patches<small><br>patches/*.patch</small>"]
  end
 subgraph s3["Helium Browser for Android"]
        n11["GN Build Configuration<small><br>args.gn</small>"]
        n12["Signed Release"]
  end
    n1["Chromium"] --> s1 & s2
    n5 --> n6
    n6 --> n7
    n7 --> n8
    s1 --> s3
    s2 --> s3
    n11 --> n12
    n5@{ shape: subproc}
    n6@{ shape: subproc}
    n7@{ shape: subproc}
    n8@{ shape: subproc}
    n9@{ shape: subproc}
    n11@{ shape: subproc}
    n12@{ shape: subproc}
    n1@{ shape: rounded}
    classDef Aqua stroke-width:1px, stroke-dasharray:none, stroke:#46EDC8, fill:#DEFFF8, color:#378E7A
    style n5 stroke:#FF6D00
    style n8 stroke:#FF6D00
```

All [Vanadium](https://github.com/GrapheneOS/Vanadium) patches are applied by default. While the full build aims to be consistent with [Helium](https://github.com/imputnet/helium-linux), downstream implementation of Helium patches is currently paused to ensure strict compliance with upstream licensing requirements. The diagram reflects the architecture of initial ported releases and serves as the target framework if resolution is achieved.

## Building

This repository provides the build script to compile on the latest Ubuntu, and may also work with other Linux distributions.

See [BUILDING.zh-CN.md](BUILDING.zh-CN.md) for the Chinese local build, incremental build, proxy, signing, and output instructions.

To build these releases yourself via CI (e.g. GitHub Actions), fork this repository. Supply your `base64` encoded `keystore.jks` and `local.properties` (containing your `keyAlias`, `keyPassword` and `storePassword`) to [**Repository secrets**](https://github.com/jqssun/android-helium-browser/blob/main/.github/workflows/build.yml#L47-L48) under **Settings** > **Secrets and variables** > **Actions**. To generate a release, go to **Actions**, select **Build**, and select **Run workflow**. Under **Runner**, you can either use a GitHub-hosted runner by entering `ubuntu-latest`, or `self-hosted` for your own hardware.

## Credits

This project would not have been possible without the huge community contributions from [Vanadium](https://github.com/GrapheneOS/Vanadium), [Helium](https://github.com/imputnet/helium), as well as [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) and various other upstream projects. All credit goes to the original authors and contributors. This project started around the same time as [Helium Browser for Linux](https://github.com/imputnet/helium-linux) but it is not officially affiliated with the upstream [Helium](https://github.com/imputnet/helium) project.

## diffent things
Here are the changes/updates I've made:

Extension Support: Enhanced the project to support CRX/ZIP archives, whereas it previously only supported loading unpacked extensions.

Extension UI/UX: Improved the interaction flow. Previously, extension options could only be accessed if the extension was pinned to the address bar. I have updated it so that clicking the Extension Icon and then selecting the specific extension will expand its options.

Dark Mode: Implemented tweaks/fixes for Dark Mode.

Developer Tools Integration: Docked the Developer Tools into the main window. It previously opened in a separate window, which made it impossible to inspect elements within the monitored window.

Special thanks to linux.do (https://linux.do/) for providing the platform and the related community-contributed sites.
