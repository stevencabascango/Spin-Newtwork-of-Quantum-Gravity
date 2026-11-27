#!/usr/bin/env bash
# Build with the installed compiler and SDK. This script never downloads files.
set -euo pipefail
cd "$(dirname "$0")/.."
desktop=1
run_tests=1
for arg in "$@"; do
  case "$arg" in
    --core-only) desktop=0 ;;
    --build-only) run_tests=0 ;;
    --help|-h)
      printf '%s\n' 'Usage: tools/build.sh [--core-only] [--build-only]' \
        'CXX selects the compiler; SNL_SFML_ROOT selects an existing SFML 2.6 SDK.'
      exit 0 ;;
    *) printf 'Unknown argument: %s\n' "$arg" >&2; exit 2 ;;
  esac
done
compiler="${CXX:-g++}"
if ! command -v "$compiler" >/dev/null 2>&1; then
  printf 'Compiler unavailable: %s. Set CXX to an installed C++ compiler.\n' "$compiler" >&2
  exit 3
fi
bin_dir="${SNL_BIN_DIR:-$PWD/bin}"
mkdir -p "$bin_dir"
flags=(-std=c++17 -Wall -Wextra -Wpedantic -O2 -I include)
suites=(core physics interaction doubly_list history metrics final)
printf 'Compiler: %s\n' "$compiler"
"$compiler" --version | head -n 1
for suite in "${suites[@]}"; do
  "$compiler" "${flags[@]}" "tests/test_${suite}.cpp" -o "$bin_dir/test_${suite}"
done
"$compiler" "${flags[@]}" src/console.cpp -o "$bin_dir/spin_console"
if (( desktop )); then
  sfml_root="${SNL_SFML_ROOT:-$PWD/.deps/sfml/usr}"
  sfml_flags=()
  if [[ -f "$sfml_root/include/SFML/Graphics.hpp" ]]; then
    version_file="$sfml_root/include/SFML/Config.hpp"
    major=$(awk '$2 == "SFML_VERSION_MAJOR" {print $3}' "$version_file")
    minor=$(awk '$2 == "SFML_VERSION_MINOR" {print $3}' "$version_file")
    if [[ "$major.$minor" != '2.6' ]]; then
      printf 'SFML 2.6 required; SDK reports %s.%s\n' "$major" "$minor" >&2; exit 3
    fi
    sfml_graphics=$(find "$sfml_root/lib" -maxdepth 2 -name 'libsfml-graphics.so' -print -quit)
    if [[ -z "$sfml_graphics" ]]; then
      printf 'SFML shared libraries unavailable under %s/lib\n' "$sfml_root" >&2; exit 3
    fi
    sfml_lib=$(dirname "$sfml_graphics")
    sfml_flags=(-I "$sfml_root/include" -L "$sfml_lib" "-Wl,-rpath-link,$sfml_lib")
    mkdir -p "$bin_dir/lib/licenses"
    shopt -s nullglob
    for lib in "$sfml_lib"/libsfml-{graphics,window,system}.so* "$sfml_lib"/libstb.so*; do
      cp -L "$lib" "$bin_dir/lib/$(basename "$lib")"
    done
    if [[ -d "$sfml_root/share/doc" ]]; then
      for license in "$sfml_root/share/doc"/*/copyright; do
        cp "$license" "$bin_dir/lib/licenses/$(basename "$(dirname "$license")").txt"
      done
    fi
  elif command -v pkg-config >/dev/null 2>&1 && pkg-config --atleast-version=2.6 sfml-graphics; then
    version=$(pkg-config --modversion sfml-graphics)
    if [[ "$version" != 2.6.* && "$version" != 2.6 ]]; then
      printf 'SFML 2.6 required; pkg-config reports %s\n' "$version" >&2; exit 3
    fi
    read -r -a sfml_flags <<< "$(pkg-config --cflags --libs sfml-graphics sfml-window sfml-system)"
  else
    printf 'SFML 2.6 SDK unavailable. Set SNL_SFML_ROOT or use --core-only.\n' >&2; exit 3
  fi
  # DT_RPATH also resolves SFML's local transitive dependencies, such as stb.
  runtime_flags=(-Wl,--disable-new-dtags '-Wl,-rpath,$ORIGIN/lib')
  "$compiler" "${flags[@]}" main.cpp src/Application/DesktopApplication.cpp src/Graphics/*.cpp \
    "${sfml_flags[@]}" "${runtime_flags[@]}" \
    -lsfml-graphics -lsfml-window -lsfml-system -o "$bin_dir/spin_network"
  "$compiler" "${flags[@]}" tests/test_ui.cpp src/Graphics/HUD.cpp \
    "${sfml_flags[@]}" "${runtime_flags[@]}" \
    -lsfml-graphics -lsfml-window -lsfml-system -o "$bin_dir/test_ui"
  suites+=(ui)
fi
if (( run_tests )); then
  for suite in "${suites[@]}"; do "$bin_dir/test_${suite}"; done
fi
printf 'Build complete: %s\n' "$bin_dir"
