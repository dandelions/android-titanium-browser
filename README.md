# Helium Browser for Android

[![GitHub](https://img.shields.io/github/downloads/jqssun/android-helium-browser/total?label=GitHub&logo=GitHub)](https://github.com/dandelions/android-helium-browser/releases)
[![license](https://img.shields.io/badge/License-GPLv2-blue.svg)](https://github.com/dandelions/android-helium-browser/blob/main/LICENSE)
[![build](https://img.shields.io/github/actions/workflow/status/jqssun/android-helium-browser/build.yml)](https://github.com/dandelions/android-helium-browser/actions/workflows/build.yml)
[![release](https://img.shields.io/github/v/release/jqssun/android-helium-browser)](https://github.com/dandelions/android-helium-browser/releases)

A privacy-focused Chromium-based web browser for Android with powerful extension support and a familiar desktop-style browsing experience.

Built on:

- [Vanadium](https://github.com/GrapheneOS/Vanadium), the hardened Chromium browser from [GrapheneOS](https://grapheneos.org)
- [Helium](https://github.com/imputnet/helium), with additional browser integration and usability improvements

[中文说明 / Chinese documentation](README.zh-CN.md)

## Highlights

- **Full extension support**: Install extensions from the Chrome Web Store, Opera Add-ons, Microsoft Edge Add-ons, or local CRX and ZIP files.
- **Flexible extension management**: Pin extensions to the toolbar, open extension popups and options pages, load unpacked extensions for development, and use extensions in Incognito mode.
- **Desktop-style extension workflow**: Manage extension actions and settings from a unified interface, including support for the built-in [Helium Extension for Android](https://github.com/jqssun/android-titanium-extension).
- **Privacy controls**: Configure WebRTC IP handling and access Chromium privacy and security settings from the browser settings.
- **Developer tools**: Use `chrome://extensions`, `chrome://flags`, and `chrome://chrome-urls`, with developer tools available directly in the browser window.
- **Modern Chromium foundation**: Benefit from current Chromium features and the security hardening provided by Vanadium.
- **Open source and transparent**: Build the browser yourself, review the source, and use published releases from GitHub.

## Downloads

Download the latest builds from [GitHub Releases](https://github.com/dandelions/android-titanium-browser/releases).

<img alt="Helium Browser for Android" src="fastlane/metadata/android/en-US/images/phoneScreenshots/1.png" />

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

## Building

This repository provides the build script to compile on the latest Ubuntu, and may also work with other Linux distributions.

See [BUILDING.zh-CN.md](BUILDING.zh-CN.md) for the Chinese local build, incremental build, proxy, signing, and output instructions.

To build these releases yourself via CI (e.g. GitHub Actions), fork this repository. Supply your `base64` encoded `keystore.jks` and `local.properties` (containing your `keyAlias`, `keyPassword` and `storePassword`) to [**Repository secrets**](https://github.com/jqssun/android-helium-browser/blob/main/.github/workflows/build.yml#L47-L48) under **Settings** > **Secrets and variables** > **Actions**. To generate a release, go to **Actions**, select **Build**, and select **Run workflow**. Under **Runner**, you can either use a GitHub-hosted runner by entering `ubuntu-latest`, or `self-hosted` for your own hardware.

## Credits

This project would not have been possible without the huge community contributions from [Vanadium](https://github.com/GrapheneOS/Vanadium), [Helium](https://github.com/imputnet/helium), as well as [ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) and various other upstream projects. All credit goes to the original authors and contributors. This project started around the same time as [Helium Browser for Linux](https://github.com/imputnet/helium-linux) but it is not officially affiliated with the upstream [Helium](https://github.com/imputnet/helium) project.
