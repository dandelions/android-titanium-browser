# Android 版 Helium Browser

[English documentation](README.md)

## 项目概览

Helium Browser for Android 是一个基于 Chromium 和 Vanadium 的 Android 浏览器，支持 Chrome 扩展、CRX/ZIP 安装、未打包扩展调试、隐私设置和开发者工具。项目同时提供现代 Android 版本，以及面向 Android 9（API 28）车机环境的适配版本。

## 主要功能

- **扩展支持**：支持 Chrome Web Store、Opera Add-ons、Microsoft Edge Add-ons，以及本地 CRX/ZIP 和未打包扩展。
- **扩展管理**：支持扩展固定、弹出窗口、扩展选项页面、隐身模式和内置 Helium Extension for Android。
- **隐私与调试**：提供 WebRTC IP 处理策略、`chrome://flags`、`chrome://extensions`、`chrome://chrome-urls` 和停靠式开发者工具。
- **车机适配**：`old-version` 分支针对 Android 9（API 28）车机环境维护工具栏、标签栏和地址栏布局。
- **底部地址栏**：车机版本为网页内容预留底部工具栏空间，避免页面被底部地址栏遮挡，并保持顶部/底部地址栏切换行为一致。

## 三个分支

| 分支 | 用途 |
| --- | --- |
| `main` | 现代 Android 基线版本，使用标准 Helium 界面。 |
| `lemur-style-app-menu` | 现代 Android 基线版本，使用 Lemur 风格应用菜单。 |
| `old-version` | Android 9（API 28）车机适配版本，包含 old-android 工具栏、标签栏和底部地址栏修复。 |

三个分支使用独立的补丁链。`old-version` 的车机适配改动保持在该分支，不会自动合并到现代 `main` 或 `lemur-style-app-menu`。

## 当前版本与发布

- **当前 Chromium/Vanadium 基线**：`159.0.8154.107`
- **车机 ARM64 发布包**：`159.0.8154.107-old-android-arm64-v8a.apk`
- **发布页面**：[v159.0.8154.107](https://github.com/dandelions/android-titanium-browser/releases/tag/v159.0.8154.107)
- **下载入口**：[GitHub Releases](https://github.com/dandelions/android-titanium-browser/releases)

## 构建

完整构建使用 `./build.sh`。ARM64 构建可以使用：

```bash
BUILD_ARM=0 \
BUILD_ARM64=1 \
BUILD_AAB=0 \
NINJA_JOBS=14 \
./build.sh
```

增量构建前必须确认 Chromium 版本与 `vanadium/args.gn` 一致，并先运行：

```bash
./hotfix_existing_src.sh chromium/src
```

详细的本地构建、增量构建、代理、签名和输出说明见 [BUILDING.zh-CN.md](BUILDING.zh-CN.md)。

## 使用扩展

可以从以下来源安装扩展：

- [Chrome Web Store](https://chromewebstore.google.com/)
- [Opera Add-ons](https://addons.opera.com/)
- [Microsoft Edge Add-ons](https://microsoftedge.microsoft.com/addons/)

也可以在内置 [Helium Extension for Android](https://github.com/jqssun/android-titanium-extension) 的选项页面中安装本地 CRX 或 ZIP 文件。测试未打包扩展时，可以打开 `chrome://extensions`，启用“开发者模式”，再通过系统文件选择器选择扩展目录。

Manifest V2（MV2）扩展仍受支持。隐身模式下可以在“管理扩展程序 → 详情”中启用“允许在隐身模式下运行”。

## 调试页面

- `chrome://chrome-urls`
- `chrome://flags`
- `chrome://extensions`

## WebRTC IP 策略

进入“菜单 → 设置 → 隐私和安全 → WebRTC IP 处理策略”可以调整 WebRTC IP 处理方式。如果默认策略导致 WebRTC 服务无法使用，可以尝试“仅默认公共接口”或“默认”。

## 免责声明

所有构建均为实验版本，可能存在预期之外的问题。本项目尽力改善 Android 浏览器的安全性和隐私保护。需要更强系统级保护时，建议使用搭载 Vanadium 的 GrapheneOS。

## 致谢

本项目使用并参考了 [Vanadium](https://github.com/GrapheneOS/Vanadium)、[Helium](https://github.com/imputnet/helium)、[ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) 及其他上游项目。感谢所有原作者和贡献者。
