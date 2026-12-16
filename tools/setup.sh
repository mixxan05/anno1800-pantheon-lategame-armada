#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if ! command -v uv >/dev/null; then
    python3 -m pip install --user uv==0.8.22
    export PATH="$HOME/.local/bin:$PATH"
fi
test -x .venv/bin/python || uv venv --python 3.11 .venv
uv pip install -q -r tools/requirements.txt
mkdir -p .build/bin
download() {
    local file=".build/$1.zip"
    if ! echo "$2  $file" | sha256sum -c --status; then
        curl --fail --location --retry 3 "$3" -o "$file"
        echo "$2  $file" | sha256sum -c
    fi
    unzip -joq "$file" "$4" -d .build/bin
    chmod +x ".build/bin/$1"
}
download rdm4-bin 6811deb89e534b8aafde491740a4f0819bcf7ded481f1008e6f3f2406ffeb2a1 \
    https://github.com/lukts30/rdm4/releases/download/v0.12.0-alpha.1/rdm4-linux-x64.zip '*/rdm4-bin'
download annomod 0ac615bc116b0d3bfe08910cdb8cfef9d5e7260aefa92d8b80eeab56a400bfb5 \
    https://github.com/jakobharder/anno-mod-loader/releases/download/v3.3.0/annomod-tools-linux-x64.zip annomod
