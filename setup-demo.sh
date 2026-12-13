#!/bin/bash
set -euo pipefail

fail() {
    printf '%s\n' "$1" >&2
    exit 1
}

[[ "$(uname -s)" == Darwin ]] || fail "Run setup-demo.sh on macOS. On Windows, use setup-demo.ps1."
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
[[ -f local_gui.py && -f "main model version/weighted_dictionary.json" ]] ||
    fail "Download and extract the full project before running this script."
if ! command -v python3 >/dev/null 2>&1 ||
    ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
    fail "Install Python 3.9 or newer from https://www.python.org/downloads/ and rerun this script."
fi

ollama_app="$HOME/Applications/Ollama.app"
if ! command -v ollama >/dev/null 2>&1; then
    if [[ -x /Applications/Ollama.app/Contents/Resources/ollama ]]; then
        ollama_app=/Applications/Ollama.app
    fi
    if [[ ! -x "$ollama_app/Contents/Resources/ollama" ]]; then
        [[ ! -e "$ollama_app" ]] || fail "Ollama.app already exists at $ollama_app. Repair the existing installation and rerun this script."
        work_dir="$(mktemp -d)"
        mount_dir="$work_dir/mount"
        attached=false
        cleanup() {
            if $attached; then
                hdiutil detach "$mount_dir" -quiet || return
            fi
            rm -rf -- "$work_dir"
        }
        trap cleanup EXIT
        trap 'exit 130' INT
        trap 'exit 143' TERM

        printf '%s\n' "Downloading Ollama from ollama.com…"
        curl --fail --location --show-error --output "$work_dir/Ollama.dmg" https://ollama.com/download/Ollama.dmg
        mkdir "$mount_dir"
        hdiutil attach "$work_dir/Ollama.dmg" -mountpoint "$mount_dir" -nobrowse -readonly -quiet
        attached=true
        codesign --verify --deep --strict "$mount_dir/Ollama.app"
        [[ -x "$mount_dir/Ollama.app/Contents/Resources/ollama" ]] ||
            fail "The downloaded Ollama app does not include the expected command-line executable."
        mkdir -p -- "$HOME/Applications"
        ditto "$mount_dir/Ollama.app" "$work_dir/Ollama.app"
        mv -n -- "$work_dir/Ollama.app" "$HOME/Applications/"
        [[ -x "$ollama_app/Contents/Resources/ollama" ]] ||
            fail "Ollama could not be installed in $HOME/Applications."
        cleanup
        trap - EXIT INT TERM
    fi
    export PATH="$ollama_app/Contents/Resources:$PATH"
fi

exec python3 local_gui.py --setup-ollama
