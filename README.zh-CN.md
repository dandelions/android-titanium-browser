<div align="center">

# Android 版 Helium Browser

**基于 Chromium、支持桌面式扩展工作流的 Android 浏览器。**

[英文文档](README.md) · [版本下载](https://github.com/dandelions/android-titanium-browser/releases) · [编译指南](BUILDING.zh-CN.md) · [问题反馈](https://github.com/dandelions/android-titanium-browser/issues)

[![GitHub Releases](https://img.shields.io/github/v/release/dandelions/android-titanium-browser?logo=github&label=release)](https://github.com/dandelions/android-titanium-browser/releases)
[![下载量](https://img.shields.io/github/downloads/dandelions/android-titanium-browser/total?logo=github&label=downloads)](https://github.com/dandelions/android-titanium-browser/releases)
[![构建](https://img.shields.io/github/actions/workflow/status/dandelions/android-titanium-browser/build.yml?label=build)](https://github.com/dandelions/android-titanium-browser/actions/workflows/build.yml)
[![许可证](https://img.shields.io/badge/license-GPLv2-blue.svg)](LICENSE)

</div>

Android 版 Helium Browser 是一个基于 [Vanadium](https://github.com/GrapheneOS/Vanadium) 的 Chromium 浏览器项目，加入了扩展安装、扩展管理、隐私设置和开发者工具等 Android 端功能。项目提供现代 Android 分支，也提供面向 **Android 9（API 28）** 的兼容分支。

> [!WARNING]
> 所有构建均为实验版本。安装到主力设备前，请先在备用设备上测试。`old-android` 和 `old-version` 分支专门面向 Android 9（API 28）兼容性，并与现代 `main`、`lemur-style-app-menu` 分支保持分离。

## 目录

- [项目特点](#项目特点)
- [下载与安装](#下载与安装)
- [日常操作](#日常操作)
- [扩展使用](#扩展使用)
- [分支说明](#分支说明)
- [从源码编译](#从源码编译)
- [项目结构](#项目结构)
- [诊断日志](#诊断日志)
- [致谢与许可证](#致谢与许可证)

## 项目特点

- **扩展支持**：支持 Chrome Web Store、Opera Add-ons、Microsoft Edge Add-ons，以及本地 CRX/ZIP 文件。
- **未打包扩展调试**：可以通过 `chrome://extensions` 的“开发者模式”加载扩展目录。
- **桌面式扩展操作**：支持固定扩展按钮、打开扩展弹出窗口和选项页面，以及配置隐身模式权限。
- **隐私控制**：可以调整 WebRTC IP 处理策略，并使用 Chromium 的隐私和安全设置。
- **开发者工具**：提供 `chrome://flags`、`chrome://chrome-urls`、`chrome://extensions` 等内部页面，支持在浏览器窗口中使用开发者工具。
- **Android 9（API 28）兼容**：`old-android` 分支包含针对 Android 9（API 28）以及部分旧车机环境的分支专用适配。
- **启动诊断**：兼容版本可以记录启动过程、应用日志、告警、Java 异常和 native 崩溃信息。

## 下载与安装

从 [GitHub Releases](https://github.com/dandelions/android-titanium-browser/releases) 下载与设备 ABI 对应的 APK：

| 文件名中的 ABI | 适用设备 |
| --- | --- |
| `arm64-v8a` | 大多数 64 位 Android 手机、平板和车机 |
| `armeabi-v7a` | 仍使用 32 位 ARM 的旧设备（仅在发布该构建时提供） |
| `aab` | Android App Bundle，适合应用商店或进一步分发 |

文件名还会包含 Chromium 版本和分支标签。例如：

```text
157.0.8103.38-old-android-arm64-v8a.apk
```

使用 ADB 安装 APK：

```bash
adb install -r path/to/157.0.8103.38-old-android-arm64-v8a.apk
```

如果设备中已经安装了同包名的浏览器，`-r` 会尝试保留应用数据。不同分支或不同签名的 APK 可能无法直接覆盖安装，此时需要先卸载旧包；卸载会清除应用数据，请提前备份书签和设置。

## 日常操作

### 打开内部页面

在地址栏输入以下地址：

| 地址 | 用途 |
| --- | --- |
| `chrome://extensions` | 安装、调试、停用和管理扩展 |
| `chrome://flags` | 尝试 Chromium 实验选项 |
| `chrome://chrome-urls` | 查看浏览器内部页面列表 |

### 调整 WebRTC IP 策略

依次打开：

**菜单 → 设置 → 隐私和安全 → WebRTC IP 处理策略**

如果某个 WebRTC 网站无法建立通话，可以尝试改为“仅默认公共接口”或“默认”。这会改变 WebRTC 的网络暴露行为，请根据自己的隐私需求选择。

### 使用扩展按钮

打开扩展菜单，点击扩展右侧的菜单按钮，可以将扩展固定到工具栏。固定后，可以从工具栏按钮直接打开扩展弹出窗口。扩展提供选项页面时，可以从扩展详情或扩展菜单进入。

## 扩展使用

### 从扩展商店安装

支持以下来源：

- [Chrome Web Store](https://chromewebstore.google.com/)
- [Opera Add-ons](https://addons.opera.com/)
- [Microsoft Edge Add-ons](https://microsoftedge.microsoft.com/addons/)

安装扩展前请确认来源和扩展权限。项目保留对 Manifest V2（MV2）扩展的支持，例如可以安装 [uBlock Origin](https://chromewebstore.google.com/detail/ublock-origin/cjpalhdlnbpafiamejdnhcphjbkeiagm)。

### 安装本地 CRX 或 ZIP

项目内置的 [Titanium Extension for Android](https://github.com/jqssun/android-titanium-extension) 提供本地扩展安装入口：

1. 打开 Titanium Extension 的选项页面。
2. 选择本地 CRX 或 ZIP 文件。
3. 在 Android 文件选择器中授予文件访问权限。
4. 完成安装后，在 `chrome://extensions` 中确认扩展已经启用。

从互联网下载的扩展文件可能包含恶意代码。安装前应检查扩展来源、权限和压缩包内容。

### 加载未打包扩展

适合扩展开发和调试：

1. 准备包含 `manifest.json` 的扩展目录。
2. 打开 `chrome://extensions`。
3. 开启“开发者模式”。
4. 点击“加载已解压的扩展程序”。
5. 使用 Android 文件选择器选择扩展目录。
6. 修改扩展文件后，在扩展页面点击重新加载。

### 在隐身模式中使用扩展

打开“管理扩展程序”，进入目标扩展的“详情”，开启“允许在隐身模式下运行”。只为可信扩展开启该选项，并检查扩展是否会读取或保存隐身页面数据。

## 分支说明

项目把现代 Android 基线和 Android 9（API 28）兼容工作放在不同分支中。补丁脚本会根据当前分支和兼容变量判断是否执行对应的补丁。

| 分支 | 用途 | 产物命名示例 |
| --- | --- | --- |
| `main` | 现代 Android 基线 | `VERSION-arm64-v8a.apk` |
| `lemur-style-app-menu` | 现代基线，使用 Lemur 风格应用菜单 | `VERSION-lemur-style-app-menu-arm64-v8a.apk` |
| `old-android` | Android 9（API 28）兼容分支，当前车机适配主要在此进行 | `VERSION-old-android-arm64-v8a.apk` |
| `old-version` | Android 9（API 28）兼容的旧分支线 | `VERSION-old-version-arm64-v8a.apk` |

`main` 和 `lemur-style-app-menu` 使用现代基线；`old-android` 和 `old-version` 使用 Android 9（API 28）兼容路径。不要把一个分支的补丁直接复制到另一组分支，除非已经确认两边的 Chromium、Android SDK、构建参数和运行环境兼容。

当前项目的 Chromium 基线是 `157.0.8103.38`。实际编译前应以目标分支中的 `vanadium/args.gn` 和已检出的 `chromium/src/chrome/VERSION` 为准。

## 从源码编译

完整说明见 [BUILDING.zh-CN.md](BUILDING.zh-CN.md)，其中包括环境准备、首次编译、增量编译、代理、签名、产物和闪退日志。

### 环境要求

- Ubuntu 24.04 或其他较新的 Debian/Ubuntu 系统。
- 新鲜 Chromium 构建建议至少 16 核 CPU、32 GB 内存和 150 GB 可用磁盘空间。
- Git、Python 3、Java 17、Android SDK/Build Tools，以及安装系统依赖所需的 `sudo` 权限。
- 可以访问 Chromium、GitHub、Google Storage 等源码和依赖站点；网络受限时设置 `BUILD_PROXY`。

Chromium 源码体积较大，首次编译耗时较长。建议使用持久化磁盘和 ccache，不要在空间不足的临时目录中进行完整构建。

### 获取源码

```bash
git clone --recursive https://github.com/dandelions/android-titanium-browser.git
cd android-titanium-browser
git submodule update --init --recursive

git checkout old-android
```

切换分支或拉取更新后同步子模块：

```bash
git submodule sync --recursive
git submodule update --init --recursive
```

### 首次完整编译

默认只编译 ARM64 APK：

```bash
BUILD_PROXY=http://192.168.2.1:37896 \
BUILD_ARM=0 \
BUILD_ARM64=1 \
BUILD_AAB=0 \
NINJA_JOBS=14 \
./build.sh
```

构建脚本会依次执行：

1. 从 `vanadium/args.gn` 读取 Chromium 版本。
2. 准备 `depot_tools`、系统依赖和构建密钥。
3. 获取对应 Chromium 源码并同步依赖。
4. 应用 Vanadium 补丁和项目的下游补丁。
5. 根据当前分支应用现代或 Android 9（API 28）兼容补丁。
6. 生成 GN 输出目录并调用 Ninja/Siso 编译。
7. 生成、签名并审查 APK/AAB 产物。

产物位于：

```text
chromium/src/out/release/
```

常用构建参数：

| 参数 | 默认值 | 作用 |
| --- | --- | --- |
| `BUILD_ARM` | `0` | 构建 `armeabi-v7a` APK |
| `BUILD_ARM64` | `1` | 构建 `arm64-v8a` APK |
| `BUILD_AAB` | `0` | 构建 ARM64 Android App Bundle |
| `NINJA_JOBS` | `14` | Ninja/Siso 并行任务数 |
| `BUILD_PROXY` | 自动读取代理环境变量 | 下载源码和依赖使用的 HTTP/HTTPS 代理 |
| `CCACHE_MAX_SIZE` | `30G` | ccache 最大容量 |

同时构建 32 位 ARM、64 位 ARM 和 AAB：

```bash
BUILD_ARM=1 BUILD_ARM64=1 BUILD_AAB=1 NINJA_JOBS=14 ./build.sh
```

### 增量编译

完整编译成功后，先确认版本一致：

```bash
grep android_default_version_name vanadium/args.gn
awk -F= '/^(MAJOR|MINOR|BUILD|PATCH)=/ { value[$1] = $2 } END { print value["MAJOR"] "." value["MINOR"] "." value["BUILD"] "." value["PATCH"] }' \
  chromium/src/chrome/VERSION
```

确认两处版本一致后，先把新的下游补丁应用到已有 Chromium 源码，再使用快速模式：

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

`FAST_LOCAL_BUILD=1` 会跳过源码准备、系统依赖安装和完整 `patch.sh` 阶段。Chromium/Vanadium 版本发生变化，或版本检查不一致时，必须删除快速模式并重新运行完整构建。

### 签名和发布

未提供正式签名配置时，脚本会在 `keys/` 中生成本地测试签名。正式构建可以准备：

```text
keys/test.jks
keys/local.properties
```

`keys/local.properties` 示例：

```properties
keyAlias=your-key-alias
keyPassword=your-key-password
storePassword=your-store-password
```

GitHub Actions 也支持通过 Base64 环境变量传入签名文件：

- `LOCAL_TEST_JKS`：`local.properties` 的 Base64 内容
- `STORE_TEST_JKS`：JKS 文件的 Base64 内容

构建完成后，可以使用 `release.sh` 选择当前分支的 APK/AAB、生成 SHA-256 校验文件并上传 GitHub Release。运行前需要安装并登录 GitHub CLI：

```bash
gh auth login
./release.sh
```

发布前请确认选择的 ABI、分支标签、Chromium 版本和签名均正确。

### GitHub Actions 编译

打开仓库的 **Actions → Build Android APK → Run workflow**，选择：

- `runner`：GitHub 托管或 self-hosted runner
- `build_arm`：是否构建 `armeabi-v7a`
- `build_arm64`：是否构建 `arm64-v8a`
- `build_aab`：是否构建 AAB
- `publish_release`：是否发布 GitHub Release

首次完整 Chromium 编译可能超过普通 GitHub 托管 runner 的时间限制。工作流提供缓存和构建状态续跑选项；大型构建建议使用 self-hosted runner。

## 项目结构

```mermaid
flowchart LR
    C[Chromium] --> V[Vanadium 子模块]
    C --> S[项目构建脚本]
    V --> VP[Vanadium 补丁]
    S --> BP[分支专用补丁]
    S --> G[args.gn / build.sh]
    VP --> O[Chromium 输出目录]
    BP --> O
    G --> O
    O --> A[签名 APK 或 AAB]
```

- `build.sh`：准备源码、选择 ABI、构建、签名和审查产物。
- `patch.sh`：完整构建时应用常规下游补丁。
- `hotfix_existing_src.sh`：对已经准备好的 Chromium 源码应用新增下游修改。
- `patch_old_android_*.py`：Android 9（API 28）兼容补丁，受分支和兼容变量控制。
- `extensions/`：下载、校验并打包内置 Titanium 扩展。
- `release.sh`：选择当前分支产物、生成校验和并发布 GitHub Release。
- `BUILDING.zh-CN.md`：完整的中文构建和故障排查参考。

## 诊断日志

Android 9（API 28）兼容构建会优先把日志写入应用专属外部目录；如果车机文件管理器无法访问 `Android/data`，会回退到 `Download/HeliumLogs`。常见文件包括：

- `helium_boot.log`：启动上下文和日志采集器状态
- `startup-logcat.txt`：启动阶段 logcat
- `application-logcat.txt`：按应用 UID 采集的日志
- `warning-error-logcat.txt`：告警和错误日志
- `crash_log.txt`：未捕获的 Java 异常
- `native-crash.txt`：native 崩溃上下文和调用栈
- `logcat-error.txt`：日志采集错误

详细路径、诊断开关和带时间过滤的 ADB 抓取命令见 [BUILDING.zh-CN.md 的启动闪退日志章节](BUILDING.zh-CN.md#7-启动闪退日志)。

设备有 root 权限时，可以在复现问题前保存完整 logcat：

```bash
mkdir -p logs
START_TIME="$(date -u '+%m-%d %H:%M:%S.%3N')"
adb exec-out su -c "logcat -b all -v threadtime -T '$START_TIME'" > logs/logcat-all.txt
```

## 致谢与许可证

本项目使用并参考了 [Vanadium](https://github.com/GrapheneOS/Vanadium)、[GrapheneOS](https://grapheneos.org)、[Helium](https://github.com/imputnet/helium)、[ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium)、Chromium 及其贡献者的工作。请同时阅读仓库内的许可证和上游声明。

项目采用 [GNU General Public License, version 2（GPLv2）](LICENSE) 发布。

<div align="center">

[English](README.md) · [中文](README.zh-CN.md)

</div>
