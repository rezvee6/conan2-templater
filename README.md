# Conan 2 project generator

A small Python script that generates a **Conan 2** C++ project with a minimal **CMake** and **GTest** setup (fmt as well). Use it to bootstrap new apps or libraries quickly.

## Features

- Conan 2 `conanfile.py` with CMakeToolchain/CMakeDeps
- CMake 3.15+ with C++17, `fmt` and GTest
- Single executable from `src/main.cpp` (fmt “Hello, world!”)
- Test executable in `tests/` with a placeholder GTest test
- Shell script `scripts/build.sh` to install deps, build, and run or test
- Default Conan profile template in `profiles/default` (customizable)

## Requirements

- Python 3.7+
- [Conan 2](https://docs.conan.io/2/) and a compatible compiler (e.g. GCC, Clang, MSVC)

## Usage

### Interactive (prompts for project name and metadata)

```bash
python3 conan-proj-gen.py
```

You will be asked for:

- **Project name** (required, alphanumeric with underscores or hyphens only) — validated immediately; you'll be re-prompted if invalid
- **License** (optional, defaults to "MIT")
- **Author** (optional, defaults to "Unknown")
- **Project URL** (optional, defaults to "https://example.com")
- **Short description** (optional, defaults to "A Conan 2 project")

The project is created in a new directory under the current working directory, named after the project name.

**Note:** If you enter a project name with spaces (e.g., "TCP parser"), you'll be prompted again. Use underscores or hyphens instead (e.g., "TCP_parser" or "TCP-parser").

### Programmatic

Load the script as a module (its filename has a hyphen, so use `importlib`):

```python
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "conan_proj_gen",
    Path("conan-proj-gen.py").resolve(),
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

mod.create_project_structure(
    project_name="my_app",
    license="MIT",
    author="Your Name",
    url="https://github.com/you/my_app",
    description="A minimal Conan2 + CMake + GTest app",
)
```

Run from the directory where you want the project folder to appear (e.g. the parent of `my_app/`).

## Generated layout

```
<project_name>/
├── conanfile.py      # Conan 2 recipe (fmt, gtest)
├── CMakeLists.txt    # Root CMake: C++17, find_package(fmt, GTest), src + tests
├── scripts/
│   └── build.sh      # conan install + conan build, then run or test
├── profiles/
│   └── default       # Default Conan profile (customize as needed)
├── src/
│   ├── CMakeLists.txt
│   └── main.cpp      # fmt "Hello, world!"
└── tests/
    ├── CMakeLists.txt
    └── test_main.cpp # One GTest placeholder test
```

## Build and run

From inside the generated project directory:

```bash
# Build and run the main executable (uses default profile)
./scripts/build.sh run

# Build and run tests (uses default profile)
./scripts/build.sh test

# Use a specific profile
./scripts/build.sh --profile default run
./scripts/build.sh --profile release test

# Use a profile from Conan home (or absolute path)
./scripts/build.sh --profile /path/to/profile run
```

`scripts/build.sh` will:

1. Create `build/` and run `conan install` and `conan build` with `--output-folder=build`
2. Then either run the app (`./src/<project_name>`) or run CTest

## Conan Profiles

Each generated project includes a `profiles/default` file that you can customize with your build settings. The build script supports using profiles via the `--profile` or `-p` option:

```bash
# Use the default profile (in profiles/default)
./scripts/build.sh --profile default run

# Use a custom profile (relative to profiles/)
./scripts/build.sh --profile release run

# Use an absolute path or Conan home profile
./scripts/build.sh --profile /path/to/profile run
```

**Profile file format:**

Edit `profiles/default` to set:
- `[settings]` — compiler, build_type, arch, os, etc.
- `[options]` — package-specific options
- `[tool_requires]` — build tools (cmake, etc.)
- `[conf]` — configuration options

Example:
```ini
[settings]
os=Linux
arch=x86_64
compiler=gcc
compiler.version=11
compiler.libcxx=libstdc++11
build_type=Release

[conf]
tools.build:jobs=4
```

To auto-detect your system settings, run:
```bash
conan profile detect --force
```

## Script review summary (changes made)

A review of the script led to these fixes and improvements:

| Issue | Change |
|-------|--------|
| **Build script usage** | Usage string said `srun\|test`; corrected to `run\|test`. |
| **Run path in build.sh** | After `cd $BUILD_DIR`, the executable is under `./src/<name>`, not `./build/src/<name>`. Fixed. |
| **Duplicate CMake target** | `src/CMakeLists.txt` had both `add_library` and `add_executable` for the same name from `main.cpp`. Kept a single `add_executable` for the app. |
| **GTest unused** | Conan required GTest but no tests existed. Added `tests/` with `test_main.cpp` and a GTest target; root CMake now `find_package(GTest)` and `add_subdirectory(tests)`. |
| **Conan package_info** | Recipe set `self.cpp_info.libs = ["{project_name}"]` although the template builds an executable, not a library. Replaced with `pass` to avoid misleading package info. |
| **Template substitution** | User fields (e.g. description with `{...}`) were passed through `.format()`, which could break or inject placeholders. Substitution switched to explicit `.replace()` for each placeholder. |
| **Project name validation** | No checks for path traversal or invalid characters. Added `_validate_project_name()` and reject empty, `..`, `/`, `\`, and non-alphanumeric (except `_` and `-`). |
| **Topics** | Conan topics updated to include the project name instead of a fixed list. |

## Tests

Tests live in `tests/test_conan_proj_gen.py` and cover:

- **Validation:** valid names, empty/whitespace, path traversal, invalid characters
- **Structure:** all expected directories and files are created
- **Content:** project name and metadata substituted in conanfile, CMake, and `scripts/build.sh`
- **Executable:** `scripts/build.sh` is chmod +x
- **Braces:** description (and other fields) with `{...}` do not break substitution
- **GTest:** tests directory contains a GTest sample and CMake integration

Run tests (from repo root):

```bash
# With pytest (optional)
pip install -r requirements-dev.txt
pytest tests/ -v

# Or with standard library only
python3 -m unittest discover -s tests -v
```

## License

Use and adapt as you like; the generator does not impose a license on projects it creates.
