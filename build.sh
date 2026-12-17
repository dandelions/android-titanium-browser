#!/bin/bash
set -e

SCRIPT_DIR=$(realpath "$(dirname "${BASH_SOURCE[0]}")")
source "$SCRIPT_DIR/common.sh"
cd "$SCRIPT_DIR"

validate_vanadium_submodule() {
    local expected_commit
    local actual_commit

    expected_commit="$(git -C "$SCRIPT_DIR" ls-tree HEAD vanadium | awk '{print $3}')"
    actual_commit="$(git -C "$SCRIPT_DIR/vanadium" rev-parse HEAD 2>/dev/null || true)"
    if [ -z "$expected_commit" ] || [ "$actual_commit" != "$expected_commit" ]; then
        echo "Vanadium submodule is not at the commit required by the current repository." >&2
        echo "Expected: ${expected_commit:-unknown}" >&2
        echo "Actual:   ${actual_commit:-missing}" >&2
        echo "Reset the old build-generated changes, then update the submodule:" >&2
        echo "  git -C vanadium reset --hard" >&2
        echo "  git -C vanadium clean -fd" >&2
        echo "  git submodule update --init --recursive" >&2
        exit 1
    fi
    if [ -n "$(git -C "$SCRIPT_DIR/vanadium" status --porcelain)" ]; then
        echo "Vanadium submodule contains local changes left by an older build." >&2
        echo "Run the following before building:" >&2
        echo "  git -C vanadium reset --hard" >&2
        echo "  git -C vanadium clean -fd" >&2
        echo "  git submodule update --init --recursive" >&2
        exit 1
    fi
}

read_chromium_version() {
    awk -F= '
        /^(MAJOR|MINOR|BUILD|PATCH)=/ { value[$1] = $2 }
        END {
            print value["MAJOR"] "." value["MINOR"] "." value["BUILD"] "." value["PATCH"]
        }
    ' "$1"
}

validate_vanadium_submodule
VERSION_ARGS="$SCRIPT_DIR/vanadium/args.gn"
if [ ! -f "$VERSION_ARGS" ]; then
    echo "Missing $VERSION_ARGS. Run: git submodule update --init --recursive" >&2
    exit 1
fi
if [ -n "${CHROMIUM_VERSION:-}" ]; then
    export VERSION="$CHROMIUM_VERSION"
else
    export VERSION=$(grep -m1 -o '[0-9]\+\(\.[0-9]\+\)\{3\}' "$VERSION_ARGS" || true)
fi
if [ -z "$VERSION" ]; then
    echo "Unable to read Chromium version from $VERSION_ARGS; set CHROMIUM_VERSION explicitly." >&2
    exit 1
fi
BUILD_ARM="${BUILD_ARM:-0}"
BUILD_ARM64="${BUILD_ARM64:-1}"
BUILD_AAB="${BUILD_AAB:-0}"
NINJA_JOBS="${NINJA_JOBS:-14}"
FAST_LOCAL_BUILD="${FAST_LOCAL_BUILD:-0}"
SKIP_SOURCE_PREPARE="${SKIP_SOURCE_PREPARE:-0}"
SKIP_SYSTEM_DEPS="${SKIP_SYSTEM_DEPS:-0}"
CCACHE_MAX_SIZE="${CCACHE_MAX_SIZE:-30G}"
BUILD_PROXY="${BUILD_PROXY:-${https_proxy:-${http_proxy:-${HTTPS_PROXY:-${HTTP_PROXY:-${ALL_PROXY:-${all_proxy:-}}}}}}}"
BUILD_VERSION_INCREMENT="${BUILD_VERSION_INCREMENT:-}"
GIT_BRANCH_NAME="$(git -C "$SCRIPT_DIR" rev-parse --abbrev-ref HEAD 2>/dev/null || true)"
if [ -n "${OUTPUT_BRANCH_TAG:-}" ]; then
    BRANCH_OUTPUT_TAG="$(printf '%s' "$OUTPUT_BRANCH_TAG" | tr -c 'A-Za-z0-9._-' '-' | sed 's/^-*//; s/-*$//')"
elif [ -n "$GIT_BRANCH_NAME" ] && [ "$GIT_BRANCH_NAME" != "main" ] && [ "$GIT_BRANCH_NAME" != "HEAD" ]; then
    BRANCH_OUTPUT_TAG="$(printf '%s' "$GIT_BRANCH_NAME" | tr -c 'A-Za-z0-9._-' '-' | sed 's/^-*//; s/-*$//')"
else
    BRANCH_OUTPUT_TAG=""
fi
if [ -n "$BRANCH_OUTPUT_TAG" ]; then
    OUTPUT_VERSION_PREFIX="${VERSION}-${BRANCH_OUTPUT_TAG}"
else
    OUTPUT_VERSION_PREFIX="${VERSION}"
fi

is_old_android_build() {
    local branch="${GIT_BRANCH_NAME:-$(git -C "$SCRIPT_DIR" rev-parse --abbrev-ref HEAD 2>/dev/null || true)}"
    # 严格分支隔离：main 和 lemur 等标准分支绝对禁止应用 API 28 配置
    if [ "$branch" = "main" ] || [ "$branch" = "lemur" ] || [ "$branch" = "lemur-style-app-menu" ]; then
        return 1
    fi
    if [ "$branch" = "old-version" ] || [ "$branch" = "old-android" ] || \
       [[ "${branch:-}" == *"old-version"* ]] || [[ "${branch:-}" == *"old-android"* ]] || \
       [[ "${OUTPUT_BRANCH_TAG:-}" == *"old-version"* ]] || [[ "${OUTPUT_BRANCH_TAG:-}" == *"old-android"* ]] || \
       [ "${OLD_VERSION:-0}" = "1" ] || [ "${OLD_ANDROID:-0}" = "1" ] || \
       [ "${DISABLE_V3_SIGNING:-0}" = "1" ] || [ "${CAR_COMPAT:-0}" = "1" ]; then
        return 0
    fi
    return 1
}

# Directory isolation scheme for build caches across variants and branches:
# - If OUT_DIR_NAME is explicitly specified, use out/${OUT_DIR_NAME}/arm and out/${OUT_DIR_NAME}/arm64.
# - If ISOLATE_ALL_BRANCHES=1, isolate each branch under out/${BRANCH_OUTPUT_TAG}/...
# - If is_old_android_build (car/old-android branch with different args.gn and SDK baseline),
#   isolate under out/old-android/arm and out/old-android/arm64 to avoid invalidating the 60,000+
#   cached compilation targets of the main / lemur branches.
# - For standard branches (main, lemur-style-app-menu) sharing the identical args.gn and C++ code,
#   default to out/arm and out/arm64 for maximum incremental build speed and cache reuse.
if [ -n "${OUT_DIR_NAME:-}" ]; then
    BRANCH_OUT_DIR="out/${OUT_DIR_NAME}"
elif [ "${ISOLATE_ALL_BRANCHES:-0}" = "1" ] && [ -n "${BRANCH_OUTPUT_TAG:-}" ]; then
    BRANCH_OUT_DIR="out/${BRANCH_OUTPUT_TAG}"
elif is_old_android_build; then
    BRANCH_OUT_DIR="out/old-android"
else
    BRANCH_OUT_DIR="out"
fi

OUT_DIR_ARM="${BRANCH_OUT_DIR}/arm"
OUT_DIR_ARM64="${BRANCH_OUT_DIR}/arm64"

if [ "$FAST_LOCAL_BUILD" = "1" ]; then
    if is_old_android_build; then
        # Remove stale APKs so artifact auditing cannot accept an older package.
        rm -f "$SCRIPT_DIR/out/tmp/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk" \
              "$SCRIPT_DIR/out/release/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk"
        BUILD_START_EPOCH="$(date +%s)"
        # Downstream Java patches must invalidate the toolbar core target before incremental builds.
        toolbar_core_obj="$SCRIPT_DIR/chromium/src/$OUT_DIR_ARM64/obj/chrome/browser/ui/android/toolbar"
        if [ -d "$toolbar_core_obj" ]; then
            echo "FAST_LOCAL_BUILD: clearing old-android toolbar core Java artifacts"
            rm -f "$toolbar_core_obj"/core_java.* "$toolbar_core_obj"/core_java*.*
            chrome_android_obj="$SCRIPT_DIR/chromium/src/$OUT_DIR_ARM64/obj/chrome/android"
            if [ -d "$chrome_android_obj" ]; then
                echo "FAST_LOCAL_BUILD: clearing old-android chrome Android Java artifacts"
                rm -f "$chrome_android_obj"/chrome_java.* "$chrome_android_obj"/chrome_java*.*
                rm -f "$chrome_android_obj"/chrome_public_apk.* "$chrome_android_obj"/chrome_public_apk*.*
            fi
        fi
    fi
    SKIP_SOURCE_PREPARE=1
    SKIP_SYSTEM_DEPS=1
    if [ -z "$BUILD_VERSION_INCREMENT" ]; then
        if [ -f "$SCRIPT_DIR/chromium/src/$OUT_DIR_ARM/args.gn" ]; then
            BUILD_VERSION_INCREMENT="$(grep -m1 '^ext_version_increment[[:space:]]*=' "$SCRIPT_DIR/chromium/src/$OUT_DIR_ARM/args.gn" 2>/dev/null | sed -E 's/.*"([^"]+)".*/\1/' || true)"
        elif [ -f "$SCRIPT_DIR/chromium/src/$OUT_DIR_ARM64/args.gn" ]; then
            BUILD_VERSION_INCREMENT="$(grep -m1 '^ext_version_increment[[:space:]]*=' "$SCRIPT_DIR/chromium/src/$OUT_DIR_ARM64/args.gn" 2>/dev/null | sed -E 's/.*"([^"]+)".*/\1/' || true)"
        elif [ -f "$SCRIPT_DIR/chromium/src/out/arm/args.gn" ]; then
            BUILD_VERSION_INCREMENT="$(grep -m1 '^ext_version_increment[[:space:]]*=' "$SCRIPT_DIR/chromium/src/out/arm/args.gn" 2>/dev/null | sed -E 's/.*"([^"]+)".*/\1/' || true)"
        elif [ -f "$SCRIPT_DIR/chromium/src/out/arm64/args.gn" ]; then
            BUILD_VERSION_INCREMENT="$(grep -m1 '^ext_version_increment[[:space:]]*=' "$SCRIPT_DIR/chromium/src/out/arm64/args.gn" 2>/dev/null | sed -E 's/.*"([^"]+)".*/\1/' || true)"
        fi
    fi
fi
BUILD_VERSION_INCREMENT_TIME=$((($(date -u +%s) - 1577836800) / 60))
case "$BUILD_VERSION_INCREMENT" in
    # A FAST_LOCAL_BUILD reuses the increment frozen in args.gn, which would make
    # every rebuild share one versionCode and block replacing an installed APK
    # that was built from the same checkout later. Keep the value monotonic.
    ''|*[!0-9]*) BUILD_VERSION_INCREMENT="$BUILD_VERSION_INCREMENT_TIME" ;;
    *)
        if [ "$BUILD_VERSION_INCREMENT" -ge "$BUILD_VERSION_INCREMENT_TIME" ]; then
            BUILD_VERSION_INCREMENT=$((BUILD_VERSION_INCREMENT + 1))
        else
            BUILD_VERSION_INCREMENT="$BUILD_VERSION_INCREMENT_TIME"
        fi
        ;;
esac

if [ "$SKIP_SOURCE_PREPARE" = "1" ] && [ -f "$SCRIPT_DIR/chromium/src/chrome/VERSION" ]; then
    LOCAL_CHROMIUM_VERSION="$(read_chromium_version "$SCRIPT_DIR/chromium/src/chrome/VERSION")"
    if [ "$LOCAL_CHROMIUM_VERSION" != "$VERSION" ]; then
        echo "FAST_LOCAL_BUILD cannot reuse Chromium $LOCAL_CHROMIUM_VERSION for repository version $VERSION." >&2
        echo "Run a full build without FAST_LOCAL_BUILD so Chromium and Vanadium are upgraded together." >&2
        exit 1
    fi
    if grep -q '^v8_enable_drumbrake[[:space:]]*=[[:space:]]*true' "$SCRIPT_DIR/args.gn" &&
        ! grep -q 'target_os == "android" ||' "$SCRIPT_DIR/chromium/src/v8/gni/v8.gni"; then
        echo "Existing Chromium source is missing the Vanadium V8 DrumBrake Android patch." >&2
        echo "Run a full build without FAST_LOCAL_BUILD to apply subproject patches." >&2
        exit 1
    fi
fi
if [ "$BUILD_ARM" != "1" ] && [ "$BUILD_ARM64" != "1" ]; then
    echo "At least one target ABI must be enabled. Set BUILD_ARM=1 or BUILD_ARM64=1." >&2
    exit 1
fi
if [ "$BUILD_AAB" = "1" ] && [ "$BUILD_ARM64" != "1" ]; then
    echo "BUILD_AAB=1 requires BUILD_ARM64=1." >&2
    exit 1
fi
case "$BUILD_VERSION_INCREMENT" in
    ''|*[!0-9]*)
        echo "BUILD_VERSION_INCREMENT must be a non-negative integer." >&2
        exit 1
        ;;
esac
if [ "$BUILD_VERSION_INCREMENT" -gt 13000000 ]; then
    echo "BUILD_VERSION_INCREMENT=$BUILD_VERSION_INCREMENT is too large for Chromium Android versionCode." >&2
    exit 1
fi
export CHROMIUM_SOURCE=https://chromium.googlesource.com/chromium/src.git # https://github.com/chromium/chromium.git
export DEBIAN_FRONTEND=noninteractive
# The script updates depot_tools explicitly during full source preparation.
# Disable depot_tools' implicit self-update during gclient/gn/autoninja so a
# long local build does not suddenly switch vpython/bootstrap behavior.
export DEPOT_TOOLS_UPDATE="${DEPOT_TOOLS_UPDATE:-0}"

configure_network_env() {
    if [ -n "$BUILD_PROXY" ]; then
        local normalized_proxy="$BUILD_PROXY"
        # Go's net/http (used by cipd/depot_tools) does not recognize the socks5h:// scheme.
        # Convert socks5h:// to socks5:// so Go's proxy resolver does not misparse the scheme
        # and trigger "lookup http on <dns>: no such host".
        if [[ "$normalized_proxy" =~ ^socks5h:// ]]; then
            normalized_proxy="socks5://${normalized_proxy#socks5h://}"
        fi
        export http_proxy="$normalized_proxy"
        export https_proxy="$normalized_proxy"
        export HTTP_PROXY="$normalized_proxy"
        export HTTPS_PROXY="$normalized_proxy"
        export all_proxy="${all_proxy:-$BUILD_PROXY}"
        export ALL_PROXY="${ALL_PROXY:-$BUILD_PROXY}"
        export no_proxy="${no_proxy:-localhost,127.0.0.1,::1}"
        export NO_PROXY="${NO_PROXY:-$no_proxy}"
        echo "Using build proxy: $normalized_proxy"
    fi

    export PIP_DEFAULT_TIMEOUT="${PIP_DEFAULT_TIMEOUT:-120}"
    export PIP_RETRIES="${PIP_RETRIES:-10}"
    export GIT_HTTP_LOW_SPEED_LIMIT="${GIT_HTTP_LOW_SPEED_LIMIT:-1000}"
    export GIT_HTTP_LOW_SPEED_TIME="${GIT_HTTP_LOW_SPEED_TIME:-300}"
}
configure_network_env

ensure_titanium_extension_bundle() {
    local bundle_dir="$SCRIPT_DIR/extensions/dist"
    local bundle_index="$bundle_dir/bundled.json"
    local bundle_crx="$bundle_dir/titanium.crx"
    # Remove any legacy helium.crx alias left by earlier gclient hook runs.
    rm -f "$bundle_dir/helium.crx"
    if [ -f "$bundle_crx" ] && grep -q '"external_crx": "titanium.crx"' "$bundle_index" 2>/dev/null; then
        return 0
    fi
    echo "Fetching Titanium extension for bundled installation..."
    python3 "$SCRIPT_DIR/extensions/bundle.py" \
        "$bundle_dir" \
        titanium \
        https://github.com/jqssun/android-titanium-extension/releases/latest/download/titanium.crx
}

ensure_titanium_extension_bundle

if [ "$SKIP_SYSTEM_DEPS" != "1" ]; then
    sudo apt-get update
    sudo apt-get install -y sudo lsb-release file nano git curl python3 python3-pillow imagemagick librsvg2-bin ccache zstd bzip2 openjdk-17-jre-headless
fi
set_keys
git config --global user.name "Helium CI"
git config --global user.email "helium-ci@localhost"

setup_ccache() {
    if command -v ccache >/dev/null 2>&1; then
        export CCACHE_DIR="${CCACHE_DIR:-$HOME/.cache/ccache}"
        export CCACHE_BASEDIR="${CCACHE_BASEDIR:-$SCRIPT_DIR}"
        export CCACHE_COMPILERCHECK="${CCACHE_COMPILERCHECK:-content}"
        export CCACHE_NOHASHDIR="${CCACHE_NOHASHDIR:-true}"
        mkdir -p "$CCACHE_DIR"
        ccache --set-config=max_size="$CCACHE_MAX_SIZE" >/dev/null 2>&1 || true
        ccache --set-config=compression=true >/dev/null 2>&1 || true
        ccache --set-config=file_clone=true >/dev/null 2>&1 || true
    fi
}
setup_ccache

append_common_gn_args() {
    if command -v ccache >/dev/null 2>&1; then
        echo 'cc_wrapper = "ccache"' >> "$1"
    fi
}

set_gn_arg() {
    local file="$1"
    local name="$2"
    local value="$3"

    if grep -q "^${name}[[:space:]]*=" "$file"; then
        sed -i "s|^${name}[[:space:]]*=.*|${name} = ${value}|" "$file"
    else
        printf '%s = %s\n' "$name" "$value" >> "$file"
    fi
}

restore_build_state() {
    if [ -n "$BUILD_STATE_ARCHIVE" ] && [ -f "$BUILD_STATE_ARCHIVE" ]; then
        echo "Restoring Chromium build state from $BUILD_STATE_ARCHIVE"
        tar -xf "$BUILD_STATE_ARCHIVE" -C .
        du -sh "$OUT_DIR_ARM" "$OUT_DIR_ARM64" out/arm out/arm64 out/tmp 2>/dev/null || true
        export BUILD_STATE_RESTORED=1
    fi
}

refresh_restored_outputs() {
    if [ "${BUILD_STATE_RESTORED:-0}" = "1" ] && [ -d "$1" ]; then
        find "$1" -exec touch -h {} +
    fi
}

show_out_dir_state() {
    local out_dir="$1"

    if [ -d "$out_dir" ]; then
        echo "Build state for $out_dir:"
        ls -lh "$out_dir"/args.gn "$out_dir"/build.ninja "$out_dir"/.ninja_log "$out_dir"/.ninja_deps "$out_dir"/.siso_deps "$out_dir"/.siso_fs_state 2>/dev/null || true
    fi
}

clean_stale_out_deps() {
    local out_dir="$1"

    rm -f \
        "$out_dir/.chromium_version" \
        "$out_dir/.helium_out_version" \
        "$out_dir/.ninja_deps" \
        "$out_dir/.ninja_log" \
        "$out_dir/.siso_deps" \
        "$out_dir/.siso_fs_state" \
        "$out_dir/.siso_last_targets" \
        "$out_dir/.siso_failed_targets" \
        "$out_dir"/gen/chrome/browser/auxiliary_search/java__header.d \
        "$out_dir"/gen/chrome/browser/magic_stack/android/java__header.d \
        "$out_dir"/obj/chrome/browser/auxiliary_search/java.turbine.jar* \
        "$out_dir"/obj/chrome/browser/magic_stack/android/java.turbine.jar*
    find "$out_dir/gen" "$out_dir/obj" -name '*.d' -delete 2>/dev/null || true
}

configure_out_dir() {
    local out_dir="$1"
    local target_cpu="$2"
    local desired_args

    mkdir -p "$out_dir"
    desired_args="$(mktemp)"
    cp "$SCRIPT_DIR/args.gn" "$desired_args"
    if [ "$target_cpu" = "arm64" ]; then
        sed -i 's/target_cpu = "arm"/target_cpu = "arm64"/' "$desired_args"
    fi
    set_gn_arg "$desired_args" ext_version_enabled true
    set_gn_arg "$desired_args" ext_version_increment "\"$BUILD_VERSION_INCREMENT\""
    append_common_gn_args "$desired_args"
    sed -i "/^default_android_sdk_version/d" "$desired_args"
    if is_old_android_build; then
        set_gn_arg "$desired_args" default_min_sdk_version 28
        set_gn_arg "$desired_args" is_desktop_android true
        set_gn_arg "$desired_args" v8_enable_drumbrake false
        set_gn_arg "$desired_args" v8_drumbrake_bounds_checks false
        # VMOS Android 9 does not provide a reliable priority-inheritance
        # futex implementation; keep old-android on regular mutexes.
        set_gn_arg "$desired_args" enable_mutex_priority_inheritance false
        set_gn_arg "$desired_args" enable_partition_lock_priority_inheritance false
    else
        sed -i "/^default_min_sdk_version/d" "$desired_args"
    fi

    if [ -f "$out_dir/build.ninja" ] && cmp -s "$desired_args" "$out_dir/args.gn"; then
        echo "GN args unchanged in $out_dir; reusing existing build.ninja."
        rm -f "$desired_args"
        refresh_restored_outputs "$out_dir"
        show_out_dir_state "$out_dir"
        return
    fi

    if [ -f "$out_dir/.helium_depfiles_version" ] && [ "$(cat "$out_dir/.helium_depfiles_version")" != "$VERSION" ]; then
        echo "Chromium version in $out_dir changed ($(cat "$out_dir/.helium_depfiles_version") -> $VERSION); clearing stale Siso/Ninja dependency logs and depfiles."
        clean_stale_out_deps "$out_dir"
    fi
    printf '%s\n' "$VERSION" > "$out_dir/.helium_depfiles_version"

    mv "$desired_args" "$out_dir/args.gn"
    gn gen "$out_dir"
    refresh_restored_outputs "$out_dir"
    show_out_dir_state "$out_dir"
}

copy_first_output() {
    local search_dir="$1"
    local name_pattern="$2"
    local destination="$3"
    local output

    output="$(find "$search_dir" -name "$name_pattern" | head -n 1)"
    test -n "$output"
    cp "$output" "$destination"
}

run_autoninja() {
    local out_dir="$1"
    shift

    if [ -n "${NINJA_JOBS:-}" ]; then
        local sisorc="build/config/siso/.sisorc"
        local tmp_sisorc
        mkdir -p "$(dirname "$sisorc")"
        tmp_sisorc="$(mktemp)"
        if [ -f "$sisorc" ]; then
            grep -v -E '^ninja --(local_jobs|remote_jobs)=' "$sisorc" > "$tmp_sisorc" || true
        fi
        printf 'ninja --local_jobs=%s\n' "$NINJA_JOBS" >> "$tmp_sisorc"
        printf 'ninja --remote_jobs=0\n' >> "$tmp_sisorc"
        mv "$tmp_sisorc" "$sisorc"
        echo "Configured Siso local jobs: $NINJA_JOBS"
    fi

    if [ -n "${NINJA_JOBS:-}" ]; then
        autoninja -C "$out_dir" -j "$NINJA_JOBS" "$@"
    else
        autoninja -C "$out_dir" "$@"
    fi
}

reset_chromium_checkout() {
    git am --abort >/dev/null 2>&1 || true
    git rebase --abort >/dev/null 2>&1 || true
    git merge --abort >/dev/null 2>&1 || true
    local git_dir
    git_dir=$(git rev-parse --git-dir 2>/dev/null || true)
    if [ -n "$git_dir" ]; then
        rm -rf "$git_dir/rebase-apply" "$git_dir/rebase-merge"
    fi

    if git rev-parse --verify HEAD >/dev/null 2>&1; then
        git reset --hard
        git clean -fd -e out/
    fi
}

reset_chromium_submodules() {
    git submodule foreach --recursive '
        git am --abort >/dev/null 2>&1 || true
        git rebase --abort >/dev/null 2>&1 || true
        git merge --abort >/dev/null 2>&1 || true
        git_dir=$(git rev-parse --git-dir 2>/dev/null || true)
        if [ -n "$git_dir" ]; then
            rm -rf "$git_dir/rebase-apply" "$git_dir/rebase-merge"
        fi
        git reset --hard >/dev/null 2>&1 || true
        git clean -fd -e out/ >/dev/null 2>&1 || true
    '
}

clear_partial_vpython_cache() {
    local cache_dir="${VPYTHON_ROOT:-$HOME/.cache/vpython-root.0}/store"

    if [ -d "$cache_dir" ]; then
        echo "Clearing partial vpython virtualenv cache under $cache_dir"
        find "$cache_dir" -maxdepth 1 -type d -name 'python_venv-*' -exec rm -rf {} +
    fi
}

run_with_vpython_retry() {
    "$@" && return 0

    echo "Command failed, clearing partial vpython cache and retrying once: $*" >&2
    clear_partial_vpython_cache
    "$@"
}

ensure_depot_tools_bootstrap() {
    export DEPOT_TOOLS_DIR="$SCRIPT_DIR/depot_tools"
    run_with_vpython_retry "$DEPOT_TOOLS_DIR/ensure_bootstrap"

    if [ ! -f "$DEPOT_TOOLS_DIR/python3_bin_reldir.txt" ]; then
        echo "depot_tools bootstrap failed: missing $DEPOT_TOOLS_DIR/python3_bin_reldir.txt" >&2
        exit 1
    fi
}

patch_filter_list_downloader() {
    local downloader="helium/android_config/filter_lists/filter_list_download.py"
    if [ ! -f "$downloader" ]; then
        return
    fi

    cat > "$downloader" <<'PY'
#!/usr/bin/env python3
#
# SPDX-License-Identifier: GPL-v2.0

import argparse
import hashlib
import os
import ssl
import sys
import time
import urllib.error
import urllib.request

FALLBACK_URLS = {
    'https://abpvn.com/filter/abpvn-IPl6HE.txt': [
        'https://raw.githubusercontent.com/abpvn/abpvn/master/filter/abpvn.txt',
    ],
}


def IsOptionalList(output):
    name = os.path.basename(output)
    return name.startswith('filter_lists_easylist_') and name != 'filter_lists_easylist.txt'


def FetchUrl(url, retries=5):
    context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    last_error = None

    for attempt in range(1, retries + 1):
        try:
            chunks = []
            with urllib.request.urlopen(url=req, context=context, timeout=120) as res:
                while True:
                    buf = res.read(65536)
                    if not buf:
                        return b''.join(chunks)
                    chunks.append(buf)
        except Exception as exc:
            last_error = exc
            print(f'warning: failed to fetch {url} on attempt {attempt}/{retries}: {exc}', file=sys.stderr)
            if attempt != retries:
                time.sleep(min(30, attempt * 5))

    raise last_error


def FetchWithFallbacks(url):
    errors = []
    for candidate in [url] + FALLBACK_URLS.get(url, []):
        try:
            return FetchUrl(candidate)
        except Exception as exc:
            errors.append(f'{candidate}: {exc}')
    raise RuntimeError('; '.join(errors))


def FetchAndGenerateFilterList(args):
    urls = sorted(list(set(args.urls)))
    output = args.output
    hasher = hashlib.new('sha256')

    os.makedirs(os.path.dirname(output), exist_ok=True)
    with open(output, 'wb') as output_file:
        for url in urls:
            if not url.startswith('https://'):
                continue
            try:
                data = FetchWithFallbacks(url)
            except Exception as exc:
                if IsOptionalList(output):
                    print(f'warning: skipping optional filter list URL {url}: {exc}', file=sys.stderr)
                    continue
                raise
            output_file.write(data)
            hasher.update(data)

    with open('.'.join([output, 'sha256']), 'w') as f:
        f.write(hasher.hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--urls', nargs='+',
                        help='URLs to download for the generated filter list.')
    parser.add_argument('--output', required=True)
    FetchAndGenerateFilterList(parser.parse_args(sys.argv[1:]))
PY
}

if [ "$SKIP_SOURCE_PREPARE" = "1" ]; then
    if [ ! -d depot_tools ]; then
        echo "FAST_LOCAL_BUILD requires an existing depot_tools directory. Run a normal build once first." >&2
        exit 1
    fi
    if [ ! -d chromium/src ]; then
        echo "FAST_LOCAL_BUILD requires an existing chromium/src checkout. Run a normal build once first." >&2
        exit 1
    fi
    export PATH="$PWD/depot_tools:$PATH"
    ensure_depot_tools_bootstrap
    cd chromium/src
else
    # https://github.com/uazo/cromite/blob/master/tools/images/chr-source/prepare-build.sh
    if [ ! -d depot_tools/.git ]; then
        git clone --depth 1 https://chromium.googlesource.com/chromium/tools/depot_tools.git
    else
        git -C depot_tools fetch --depth 1 origin
        git -C depot_tools reset --hard origin/HEAD
    fi
    export PATH="$PWD/depot_tools:$PATH"
    ensure_depot_tools_bootstrap
    mkdir -p chromium/src
    cd chromium/src
    git init
    git config user.name "Helium CI"
    git config user.email "helium-ci@localhost"
    reset_chromium_checkout
    if ! git remote get-url origin >/dev/null 2>&1; then
        git remote add origin $CHROMIUM_SOURCE
    else
        git remote set-url origin $CHROMIUM_SOURCE
    fi
    git fetch --depth 1 $CHROMIUM_SOURCE +refs/tags/$VERSION:chromium_$VERSION
    git checkout -f $VERSION
    cp "$SCRIPT_DIR/.gclient" ../.gclient
    git submodule foreach git config -f ./.git/config submodule.$name.ignore all
    git config --add remote.origin.fetch '+refs/tags/*:refs/tags/*'
    git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main || true
    reset_chromium_submodules

    # Work on a temporary patch copy. Older versions modified the Vanadium
    # submodule in place, which prevented future git submodule updates.
    VANADIUM_PATCH_DIR="$(mktemp -d)"
    cleanup_vanadium_patch_dir() {
        if [ -n "${VANADIUM_PATCH_DIR:-}" ] && [ -d "$VANADIUM_PATCH_DIR" ]; then
            rm -rf "$VANADIUM_PATCH_DIR"
        fi
    }
    trap cleanup_vanadium_patch_dir EXIT
    cp -a "$SCRIPT_DIR/vanadium/patches/." "$VANADIUM_PATCH_DIR/"

    # https://grapheneos.org/build#browser-and-webview
    rm -f $VANADIUM_PATCH_DIR/*trichrome*.patch
    rm -f $VANADIUM_PATCH_DIR/*{detailed,supported}-language*.patch
    rm -f $VANADIUM_PATCH_DIR/*javascript-optimizer-{site-setting,settings-UI}.patch
    rm -f $VANADIUM_PATCH_DIR/*component-updates.patch
    rm -f $VANADIUM_PATCH_DIR/*{pdf,PDF,for-content-public,toolbar-button,configs-from-config-app,config-app-parsing,new-tab-card,predictive-back}*.patch
    if [ "${CAR_COMPAT:-1}" != "0" ]; then
        rm -f $VANADIUM_PATCH_DIR/*original-package*.patch
    fi
    # rm -rf $SCRIPT_DIR/vanadium/patches/*crashpad*.patch
    replace "$VANADIUM_PATCH_DIR" "VANADIUM" "HELIUM"
    replace "$VANADIUM_PATCH_DIR" "Vanadium" "Helium"
    replace "$VANADIUM_PATCH_DIR" "vanadium" "helium"
    rm -rf .git/rebase-apply .git/rebase-merge 2>/dev/null || true
    git am --whitespace=nowarn --keep-non-patch $VANADIUM_PATCH_DIR/*.patch
    cleanup_vanadium_patch_dir
    VANADIUM_PATCH_DIR=""
    trap - EXIT
    patch_filter_list_downloader

    cd ..
    git -C src symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main 2>/dev/null || true
    gclient sync -D --no-history --nohooks
    cd src
    reset_chromium_submodules
    cd ..
    run_with_vpython_retry gclient runhooks
    cd src
    rm -rf third_party/angle/third_party/VK-GL-CTS/
    if [ "$SKIP_SYSTEM_DEPS" != "1" ]; then
        ./build/install-build-deps.sh --no-prompt
    fi
fi

# https://github.com/imputnet/helium-linux/blob/main/scripts/shared.sh
# python3 "${SCRIPT_DIR}/helium/utils/name_substitution.py" --sub -t .
# python3 "${SCRIPT_DIR}/helium/utils/helium_version.py" --tree "${SCRIPT_DIR}/helium" --chromium-tree .
# python3 "${SCRIPT_DIR}/helium/utils/generate_resources.py" "${SCRIPT_DIR}/helium/resources/generate_resources.txt" "${SCRIPT_DIR}/helium/resources"
# python3 "${SCRIPT_DIR}/helium/utils/replace_resources.py" "${SCRIPT_DIR}/helium/resources/helium_resources.txt" "${SCRIPT_DIR}/helium/resources" .

run_clean_patch_and_hotfixes() {
    local snapshot_dir
    local rel_file

    snapshot_dir="$(mktemp -d)"
    while IFS= read -r rel_file; do
        [ -n "$rel_file" ] && [ -f "$rel_file" ] || continue
        cp --parents -p "$rel_file" "$snapshot_dir/"
    done < <(
        git diff --name-only HEAD 2>/dev/null || true
        printf '%s\n' \
            "third_party/devtools-frontend/src/front_end/entrypoint_template.html" \
            "third_party/devtools-frontend/src/front_end/panels/settings/settingsScreen.css"
    )

    git checkout -f HEAD
    git -C third_party/devtools-frontend/src checkout -f HEAD -- \
        front_end/entrypoint_template.html \
        front_end/panels/settings/settingsScreen.css 2>/dev/null || true
    patch_filter_list_downloader
    source "$SCRIPT_DIR/patch.sh"
    "$SCRIPT_DIR/hotfix_existing_src.sh" "$PWD"

    (
        cd "$snapshot_dir"
        find . -type f | while IFS= read -r rel_file; do
            rel_file="${rel_file#./}"
            if [ -f "$OLDPWD/$rel_file" ] && cmp -s "$rel_file" "$OLDPWD/$rel_file"; then
                touch -r "$rel_file" "$OLDPWD/$rel_file"
            fi
        done
    )
    rm -rf "$snapshot_dir"
    printf '%s\n' "$VERSION" > .helium_patched_version
    printf '%s\n' "$VERSION" > .helium_clean_patched_version
}

if [ "$SKIP_SOURCE_PREPARE" != "1" ]; then
    source "$SCRIPT_DIR/patch.sh"
    printf '%s\n' "$VERSION" > .helium_patched_version
    printf '%s\n' "$VERSION" > .helium_clean_patched_version
elif [ "$FAST_LOCAL_BUILD" = "1" ]; then
    if [ "$(cat .helium_clean_patched_version 2>/dev/null || true)" != "$VERSION" ]; then
        echo "Resetting tracked files in chromium/src to clean HEAD and applying patch.sh + hotfixes once for Chromium $VERSION."
        run_clean_patch_and_hotfixes
    else
        "$SCRIPT_DIR/hotfix_existing_src.sh" "$PWD"
    fi
fi
restore_build_state

if [ "$SKIP_SYSTEM_DEPS" != "1" ]; then
    sudo dpkg --add-architecture i386
    sudo apt-get update
    sudo apt-get install -y libgcc-s1:i386
fi
RELEASE_DIR="$SCRIPT_DIR/chromium/src/out/release"
mkdir -p "$OUT_DIR_ARM" "$OUT_DIR_ARM64" out/tmp "$RELEASE_DIR"
echo "Build options: BUILD_ARM=$BUILD_ARM BUILD_ARM64=$BUILD_ARM64 BUILD_AAB=$BUILD_AAB BUILD_VERSION_INCREMENT=$BUILD_VERSION_INCREMENT NINJA_JOBS=${NINJA_JOBS:-auto} OUTPUT_PREFIX=$OUTPUT_VERSION_PREFIX OUT_DIR_ARM=$OUT_DIR_ARM OUT_DIR_ARM64=$OUT_DIR_ARM64"

if [ "$BUILD_ARM" = "1" ]; then
    if [ "${SKIP_ARM32:-0}" = "1" ]; then
        echo "SKIP_ARM32=1: Skipping arm32 compilation as requested."
    else
        configure_out_dir "$OUT_DIR_ARM" arm
        run_autoninja "$OUT_DIR_ARM" chrome_public_apk
        copy_first_output "$OUT_DIR_ARM/apks" 'Chrome*.apk' "out/tmp/${OUTPUT_VERSION_PREFIX}-armeabi-v7a.apk"
    fi
fi

if [ "$BUILD_ARM64" = "1" ]; then
    configure_out_dir "$OUT_DIR_ARM64" arm64
    arm64_targets="chrome_public_apk"
    if [ "$BUILD_AAB" = "1" ]; then
        arm64_targets="$arm64_targets chrome_public_bundle"
    fi
    run_autoninja "$OUT_DIR_ARM64" $arm64_targets
    copy_first_output "$OUT_DIR_ARM64/apks" 'Chrome*.apk' "out/tmp/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk"
    if [ "$BUILD_AAB" = "1" ]; then
        copy_first_output "$OUT_DIR_ARM64/apks" 'Chrome*.aab' "out/tmp/${OUTPUT_VERSION_PREFIX}-arm64-v8a.aab"
    fi
fi

export PATH=$PWD/third_party/jdk/current/bin/:$PATH
export ANDROID_HOME=$PWD/third_party/android_sdk/public
release_outputs=""
if [ "$BUILD_ARM" = "1" ]; then
    if [ -s "out/tmp/${OUTPUT_VERSION_PREFIX}-armeabi-v7a.apk" ]; then
        sign_apk "out/tmp/${OUTPUT_VERSION_PREFIX}-armeabi-v7a.apk" "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-armeabi-v7a.apk"
        release_outputs="$release_outputs $RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-armeabi-v7a.apk"
    elif [ -s "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-armeabi-v7a.apk" ]; then
        if [ "${CAR_COMPAT:-0}" = "1" ] || [ "${DISABLE_V3_SIGNING:-0}" = "1" ]; then
            local_apksigner=$(find "$ANDROID_HOME/build-tools" -name apksigner 2>/dev/null | sort | tail -n 1 || true)
            local_aapt=$(find "$ANDROID_HOME" -name aapt -o -name aapt2 2>/dev/null | sort | tail -n 1 || true)
            local needs_update=0
            if [ -n "$local_apksigner" ] && [ -x "$local_apksigner" ]; then
                if ! "$local_apksigner" verify --verbose "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-armeabi-v7a.apk" 2>&1 | grep -q "Verified using v2 scheme (APK Signature Scheme v2): true"; then
                    needs_update=1
                fi
            fi
            if [ -n "$local_aapt" ] && [ -x "$local_aapt" ]; then
                dump_info="$("$local_aapt" dump badging "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-armeabi-v7a.apk" 2>/dev/null || true)"
                if ! echo "$dump_info" | grep -qE "minSdkVersion:'(24|28)'"; then
                    needs_update=1
                fi
                if ! echo "$dump_info" | grep -q "targetSdkVersion:'34'"; then
                    needs_update=1
                fi
            fi
            if [ "$needs_update" = "1" ]; then
                echo "Notice: Existing $RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-armeabi-v7a.apk needs manifest patch or V2 signature; updating in place..."
                sign_apk "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-armeabi-v7a.apk" "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-armeabi-v7a.apk"
            fi
        fi
        release_outputs="$release_outputs $RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-armeabi-v7a.apk"
    fi
fi
if [ "$BUILD_ARM64" = "1" ]; then
    if [ -s "out/tmp/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk" ]; then
        sign_apk "out/tmp/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk" "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk"
        release_outputs="$release_outputs $RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk"
    elif [ -s "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk" ]; then
        if [ "${CAR_COMPAT:-0}" = "1" ] || [ "${DISABLE_V3_SIGNING:-0}" = "1" ]; then
            local_apksigner=$(find "$ANDROID_HOME/build-tools" -name apksigner 2>/dev/null | sort | tail -n 1 || true)
            local_aapt=$(find "$ANDROID_HOME" -name aapt -o -name aapt2 2>/dev/null | sort | tail -n 1 || true)
            local needs_update=0
            if [ -n "$local_apksigner" ] && [ -x "$local_apksigner" ]; then
                if ! "$local_apksigner" verify --verbose "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk" 2>&1 | grep -q "Verified using v2 scheme (APK Signature Scheme v2): true"; then
                    needs_update=1
                fi
            fi
            if [ -n "$local_aapt" ] && [ -x "$local_aapt" ]; then
                dump_info="$("$local_aapt" dump badging "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk" 2>/dev/null || true)"
                if ! echo "$dump_info" | grep -qE "minSdkVersion:'(24|28)'"; then
                    needs_update=1
                fi
                if ! echo "$dump_info" | grep -q "targetSdkVersion:'34'"; then
                    needs_update=1
                fi
            fi
            if [ "$needs_update" = "1" ]; then
                echo "Notice: Existing $RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk needs manifest patch or V2 signature; updating in place..."
                sign_apk "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk" "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk"
            fi
        fi
        release_outputs="$release_outputs $RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk"
    fi
    if [ "$BUILD_AAB" = "1" ]; then
        if [ -s "out/tmp/${OUTPUT_VERSION_PREFIX}-arm64-v8a.aab" ]; then
            sign_aab "out/tmp/${OUTPUT_VERSION_PREFIX}-arm64-v8a.aab" "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.aab"
            release_outputs="$release_outputs $RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.aab"
        elif [ -s "$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.aab" ]; then
            release_outputs="$release_outputs $RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.aab"
        fi
    fi
fi
if is_old_android_build; then
    final_apk="out/tmp/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk"
    if [ ! -f "$final_apk" ]; then
        final_apk="$RELEASE_DIR/${OUTPUT_VERSION_PREFIX}-arm64-v8a.apk"
    fi
    if [ ! -f "$final_apk" ]; then
        final_apk="$SCRIPT_DIR/$OUT_DIR_ARM64/apks/ChromePublic.apk"
    fi
    if [ ! -f "$final_apk" ]; then
        echo "FINAL_ARTIFACT_AUDIT ERROR: ARM64 APK not found for the current build." >&2
        exit 1
    fi
    echo "FINAL_ARTIFACT_AUDIT CHECK $final_apk"
    final_apk_mtime="$(stat -c %Y "$final_apk")"
    if [ -n "${BUILD_START_EPOCH:-}" ] && [ "$final_apk_mtime" -lt "$BUILD_START_EPOCH" ]; then
        echo "FINAL_ARTIFACT_AUDIT ERROR: APK predates this build start." >&2
        exit 1
    fi
    stat -c 'FINAL_ARTIFACT_AUDIT FILE %y %s bytes' "$final_apk"
    artifact_marker_found=0
    while IFS= read -r dex_entry; do
        if unzip -p "$final_apk" "$dex_entry" | grep -aFq "Helium: diagnose old-android tab strip layout state. hide="; then
            artifact_marker_found=1
            echo "FINAL_ARTIFACT_AUDIT MARKER_FOUND $dex_entry"
            break
        fi
    done < <(unzip -Z1 "$final_apk" | grep -E '^classes([0-9]+)?[.]dex$')
    if [ "$artifact_marker_found" -ne 1 ]; then
        echo "FINAL_ARTIFACT_AUDIT ERROR: current ARM64 APK does not contain the audited old-android toolbar marker." >&2
        exit 1
    fi
    echo "FINAL_ARTIFACT_AUDIT PASS: current ARM64 APK contains the audited old-android toolbar marker."
fi
echo "Build outputs:"
ls -lh $release_outputs

if [ -n "$release_outputs" ]; then
    mkdir -p out/release
    marker="$RELEASE_DIR/.last_build_outputs"
    tmp_marker=$(mktemp)
    if [ "${RESET_BUILD_OUTPUTS:-0}" != "1" ] && [ -f "$marker" ]; then
        while IFS= read -r line || [ -n "$line" ]; do
            bname=$(basename "$line")
            [ -n "$bname" ] || continue
            [ -f "$RELEASE_DIR/$bname" ] || continue
            case "$bname" in
                "$VERSION"*) ;;
                *) continue ;;
            esac
            # Remove previous outputs of the branch currently being built so they are replaced by the new outputs
            if [ "$OUTPUT_VERSION_PREFIX" = "$VERSION" ]; then
                case "$bname" in
                    "$VERSION"-arm64-v8a.*|"$VERSION"-armeabi-v7a.*|"$VERSION"-x86_64.*|"$VERSION"-x86.*)
                        continue ;;
                esac
            else
                case "$bname" in
                    "${OUTPUT_VERSION_PREFIX}"-*)
                        continue ;;
                esac
            fi
            printf '%s\n' "$bname" >> "$tmp_marker"
        done < "$marker"
    fi

    for ro in $release_outputs; do
        bname=$(basename "$ro")
        printf '%s\n' "$bname" >> "$tmp_marker"
    done
    sort -u "$tmp_marker" > "$marker"
    rm -f "$tmp_marker"
fi
