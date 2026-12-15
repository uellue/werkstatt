#!/bin/sh
# Installs the programs check.sh needs beside the distribution's packages, at the releases enrolment/installs
# names: pre-commit from PyPI into a virtual environment, and gitleaks's release archive for linux x64, checked
# against the SHA256 on the list's gitleaks= line before it is unpacked. For CI (.github/workflows/check.yml);
# in an agent machine the enrolment installs them (enrolment/place.d/20-installs).
#   tools/install_check_tools.sh DIR     installs into DIR, an absolute path (a new or empty folder); the
#                                        programs are in DIR/bin
# It needs curl, sha256sum, tar, gzip, and a Python 3.11 or later with venv as python3, python3.12 or python3.11
# (Debian and Ubuntu: the package python3-venv, or python3.11-venv on Ubuntu 22.04; Rocky 9: python3.12).
set -eu
case "${1-}" in
    /*) ;;
    *) echo "Usage: tools/install_check_tools.sh DIR, where DIR is an absolute path" >&2; exit 2 ;;
esac
if [ "$#" -ne 1 ]; then
    echo "Usage: tools/install_check_tools.sh DIR, where DIR is an absolute path" >&2
    exit 2
fi
dir=$1
list="$(dirname "$0")/../enrolment/installs"
pre_commit=$(sed -n 's/^pre-commit=//p' "$list")
gitleaks_line=$(sed -n 's/^gitleaks=//p' "$list")
gitleaks_version=${gitleaks_line%% *}
gitleaks_sha256=${gitleaks_line#* }
case "$pre_commit" in
    *[!0-9.]* | "") echo "install_check_tools: enrolment/installs names no pre-commit release" >&2; exit 1 ;;
esac
case "$gitleaks_version" in
    *[!0-9.]* | "") echo "install_check_tools: enrolment/installs names no gitleaks release" >&2; exit 1 ;;
esac
if [ "${#gitleaks_sha256}" -ne 64 ]; then
    echo "install_check_tools: the gitleaks= line of enrolment/installs names no SHA256" >&2
    exit 1
fi

for program in curl sha256sum tar gzip; do
    command -v "$program" >/dev/null 2>&1 || {
        echo "install_check_tools: $program is not installed; it is needed to fetch and unpack gitleaks" >&2
        exit 1
    }
done
mkdir -p "$dir/bin"
archive="gitleaks_${gitleaks_version}_linux_x64.tar.gz"
curl -fsSL -o "$dir/$archive" \
    "https://github.com/gitleaks/gitleaks/releases/download/v$gitleaks_version/$archive"
echo "$gitleaks_sha256  $dir/$archive" | sha256sum -c --quiet - || {
    echo "install_check_tools: $archive does not match the SHA256 of enrolment/installs; nothing was unpacked" >&2
    exit 1
}
tar -xzf "$dir/$archive" -C "$dir/bin" gitleaks
rm -f "$dir/$archive"

python=
for candidate in python3 python3.12 python3.11; do
    if "$candidate" -I -c 'import sys, venv, ensurepip; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
        python=$candidate
        break
    fi
done
if [ -z "$python" ]; then
    echo "install_check_tools: no Python 3.11 or later with venv (tried python3, python3.12, python3.11);" \
         "pre-commit $pre_commit needs one" >&2
    exit 1
fi

"$python" -m venv "$dir/pre-commit"
"$dir/pre-commit/bin/python" -m pip install --quiet --disable-pip-version-check "pre-commit==$pre_commit"
ln -sf "$dir/pre-commit/bin/pre-commit" "$dir/bin/pre-commit"
"$dir/bin/pre-commit" --version
echo "gitleaks $("$dir/bin/gitleaks" version)"
