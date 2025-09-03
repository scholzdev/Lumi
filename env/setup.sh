#!/bin/bash
set -euo pipefail

# Constants
BASEDIR="$(cd "$(dirname "$0")" && pwd)/.."
ENVDIR="${BASEDIR}/env/.venv"
PYPROJECT="${BASEDIR}/pyproject.toml"

# Function definitions
usage() {
    echo "usage:
  $0 [-c] [-p PYTHON_VERSION] [dependency group...]  set up an environment with the specified optional dependency groups and Python version
  $0 -r                                              remove an existing environment" >&2
    exit 0
}

check_conda() {
    command -v conda &>/dev/null || { echo "conda not available" >&2; exit 1; }
}

check_system() {
    case "$(uname)-$(uname -m)" in
        Linux-x86_64) echo "Linux-x86_64";;
        Darwin-arm64) echo "Darwin-arm64"; cuda=false ;;
        CYGWIN*|MINGW*) echo "Windows";;
        *) echo "unknown system (only Linux-x86_64, Darwin-arm64, and Windows are supported)" >&2; exit 1 ;;
    esac
}

handle_existing_env() {
    if [ -d "${ENVDIR}/conda-meta" ]; then
        if ! $remove_only; then
            read -p "environment directory (${ENVDIR}) already exists. remove (y/n)? " -r response
            [[ $response =~ ^[Yy]$ ]] || { echo "ok" >&2; exit 0; }
        fi
        conda remove -p "${ENVDIR}" -q -y --all
    fi
}

get_python_version_from_toml() {
    # Extracts Python version from pyproject.toml and converts it for conda
    local raw_version
    raw_version=$(sed -nE "s/^[[:space:]]*python[[:space:]]*=[[:space:]]*['\"]\^?~?([^'\"]*)['\"].*/\1/p" "${PYPROJECT}")

    # Fall back to 3.12 if not found
    raw_version=${raw_version:-3.12}

    # Convert ~=3.11.0 or ^3.11 to conda-compatible format
    # For now, we just grab the major.minor part
    python_version=$(echo "$raw_version" | cut -d. -f1,2)

    echo "$python_version"
}


create_env() {
    [ ! -e "${ENVDIR}" ] || { echo "environment path (${ENVDIR}) exists and does not seem to be a conda environment" >&2; exit 1; }
    conda create -p "${ENVDIR}" -c conda-forge -q -y python="${python_version}"
    conda run --no-capture-output -p "${ENVDIR}" pip install --upgrade pip setuptools poetry
}

install_dependencies() {
    cd "${BASEDIR}"
    [ -f "${BASEDIR}/env/tokens.sh" ] && source "${BASEDIR}/env/tokens.sh"
    conda run --no-capture-output -p "${ENVDIR}" poetry install --no-root ${groups}
}

# Main script
cuda=false
remove_only=false
groups=""
python_version=""

while getopts "crp:" opt; do
    case $opt in
        c) cuda=true ;;
        r) remove_only=true ;;
        p) python_version="$OPTARG" ;;
        *) usage ;;
    esac
done
shift $((OPTIND - 1))

[ $# -gt 0 ] && groups=$(printf " --with %s" "$@")

check_conda
check_system

# Get Python version from pyproject.toml if not provided as a parameter
if [ -z "$python_version" ]; then
    get_python_version_from_toml
fi
echo "Using Python version: ${python_version}"

handle_existing_env
$remove_only && exit 0
create_env
install_dependencies
