#!/usr/bin/env bash
# Run pytest against ASan/UBSan-instrumented pybind11, nanobind, or Fortran shared extensions.
#
# Why this exists:
# Importing a C++/Fortran shared library compiled with -fsanitize=address into an
# uninstrumented Python binary fails immediately unless the exact matching ASan runtime
# DSO (GCC libasan vs Clang/IntelLLVM libclang_rt.asan) is preloaded ahead of libc,
# and Python's arena allocator triggers false leak reports unless detect_leaks=0 is set.
#
# Pass --ext with the locally built extension to inspect its runtime, or
# set ASAN_RUNTIME to the exact shared library from the compiler used to build it.
# Inspect only trusted, locally built binaries.
#
# Usage:
#   ./scripts/run_sanitized_pytest.sh --ext build/my_cpp_ext.cpython-312-x86_64-linux-gnu.so tests/ -q

set -euo pipefail

EXT_PATH=""
if [[ "${1:-}" == "--ext" ]]; then
  if [[ $# -lt 2 || ! -f "$2" ]]; then
    printf 'ERROR: --ext requires a built extension file.\n' >&2
    exit 2
  fi
  EXT_PATH="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
  shift 2
fi

OS_NAME="$(uname -s)"
PYTHON_BIN="${PYTHON:-python3}"

if ! PYTHON_RESOLVED="$(command -v "${PYTHON_BIN}" 2>/dev/null)"; then
  echo "ERROR: Python executable '${PYTHON_BIN}' not found on PATH." >&2
  exit 1
fi

# Guard against macOS System Integrity Protection (SIP) silently stripping DYLD_INSERT_LIBRARIES
if [[ "${OS_NAME}" == "Darwin" ]]; then
  PYTHON_REAL="$("${PYTHON_BIN}" -c 'import os, sys; print(os.path.realpath(sys.executable))' 2>/dev/null || echo "${PYTHON_RESOLVED}")"
  if [[ "${PYTHON_RESOLVED}" == /usr/bin/* || "${PYTHON_REAL}" == /usr/bin/* || "${PYTHON_REAL}" == /Library/Developer/CommandLineTools/* ]]; then
    echo "ERROR: '${PYTHON_BIN}' resolves to an Apple SIP-protected system binary (${PYTHON_RESOLVED})." >&2
    echo "macOS SIP silently strips DYLD_INSERT_LIBRARIES on /usr/bin binaries." >&2
    echo "Activate a Conda, Spack, Homebrew, uv, or pyenv virtual environment and re-run." >&2
    exit 1
  fi
fi

detect_asan_from_binary() {
  local bin="$1"
  [[ -f "${bin}" ]] || return 1
  if [[ "${OS_NAME}" == "Darwin" ]]; then
    if command -v otool >/dev/null 2>&1; then
      local hit
      hit="$(otool -L "${bin}" 2>/dev/null | awk '/libclang_rt\.asan|libasan/ {print $1; exit}')"
      if [[ -n "${hit}" && -f "${hit}" ]]; then
        echo "${hit}"
        return 0
      fi
    fi
  else
    if command -v ldd >/dev/null 2>&1; then
      local hit
      hit="$(ldd "${bin}" 2>/dev/null | awk '/libasan\.so|libclang_rt\.asan/ {for (i=1;i<=NF;i++) if ($i ~ /^\//) {print $i; exit}}')"
      if [[ -n "${hit}" && -f "${hit}" ]]; then
        echo "${hit}"
        return 0
      fi
    fi
  fi
  return 1
}

ASAN_DSO="${ASAN_RUNTIME:-}"
if [[ -z "${ASAN_DSO}" && -n "${EXT_PATH}" ]]; then
  ASAN_DSO="$(detect_asan_from_binary "${EXT_PATH}" || true)"
fi
if [[ -z "${ASAN_DSO}" || ! -f "${ASAN_DSO}" ]]; then
  echo "ERROR: Could not locate the matching ASan runtime." >&2
  echo "Pass --ext for a locally built ASan extension, or set ASAN_RUNTIME." >&2
  exit 1
fi

export ASAN_OPTIONS="${ASAN_OPTIONS:-detect_leaks=0:halt_on_error=1:abort_on_error=1:symbolize=1}"
export UBSAN_OPTIONS="${UBSAN_OPTIONS:-halt_on_error=1:print_stacktrace=1}"

if [[ "${OS_NAME}" == "Darwin" ]]; then
  echo "[run_sanitized_pytest] Preloading ASan runtime (macOS): ${ASAN_DSO}" >&2
  DYLD_INSERT_LIBRARIES="${ASAN_DSO}" exec "${PYTHON_BIN}" -m pytest "$@"
else
  echo "[run_sanitized_pytest] Preloading ASan runtime (Linux): ${ASAN_DSO}" >&2
  LD_PRELOAD="${ASAN_DSO}${LD_PRELOAD:+:${LD_PRELOAD}}" exec "${PYTHON_BIN}" -m pytest "$@"
fi
