import os
import re


def _validate_project_name(name: str) -> None:
    """Raise ValueError if project name is invalid (path traversal or illegal chars)."""
    if not name or not name.strip():
        raise ValueError("Project name cannot be empty")
    if re.search(r'[^\w\-]', name) or ".." in name or "/" in name or "\\" in name:
        raise ValueError(
            "Project name must be alphanumeric with only underscores or hyphens"
        )


def create_project_structure(project_name, license, author, url, description):
    project_name = project_name.strip()
    _validate_project_name(project_name)

    # Define directory and file structure
    project_root = os.path.join(os.getcwd(), project_name)
    src_dir = os.path.join(project_root, "src")
    tests_dir = os.path.join(project_root, "tests")
    scripts_dir = os.path.join(project_root, "scripts")
    profiles_dir = os.path.join(project_root, "profiles")
    os.makedirs(src_dir, exist_ok=True)
    os.makedirs(tests_dir, exist_ok=True)
    os.makedirs(scripts_dir, exist_ok=True)
    os.makedirs(profiles_dir, exist_ok=True)

    # Template contents
    conanfile_content = """from conan import ConanFile
from conan.tools.cmake import CMake, CMakeToolchain, CMakeDeps

class {project_name_class}(ConanFile):
    name = "{project_name}"
    version = "1.0"
    license = "{license}"
    author = "{author}"
    url = "{url}"
    description = "{description}"
    topics = ("example", "conan", "{project_name}")
    settings = "os", "compiler", "build_type", "arch"
    generators = "CMakeDeps", "CMakeToolchain"
    requires = ("fmt/10.1.1", "gtest/1.15.0")

    def build(self):
        cmake = CMake(self)
        cmake.configure()
        cmake.build()

    def package(self):
        cmake = CMake(self)
        cmake.install()

    def package_info(self):
        pass
"""

    cmakelists_content = """cmake_minimum_required(VERSION 3.15)
project({project_name})

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED True)
find_package(fmt REQUIRED)
find_package(GTest REQUIRED)

enable_testing()
add_subdirectory(src)
add_subdirectory(tests)
"""

    build_script_content = """#!/bin/bash

# Parse arguments
ACTION=""
PROFILE=""
while [[ $# -gt 0 ]]; do
    case $1 in
        run|test)
            ACTION="$1"
            shift
            ;;
        --profile|-p)
            PROFILE="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Ensure action is provided
if [ -z "$ACTION" ]; then
    echo "Usage: $0 [--profile|-p PROFILE] run|test"
    exit 1
fi

# Get the directory where this script is located, then go to project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT" || exit 1

# Define the build directory
BUILD_DIR="build"

# Create the build directory if it doesn't exist
mkdir -p $BUILD_DIR

# Set profile flag if profile is specified
PROFILE_FLAG=""
if [ -n "$PROFILE" ]; then
    # If profile doesn't start with / or ./ or ../, treat as relative to profiles/
    if [[ ! "$PROFILE" =~ ^(/|\./|\.\./) ]]; then
        PROFILE_FLAG="--profile=./profiles/$PROFILE"
    else
        PROFILE_FLAG="--profile=$PROFILE"
    fi
    echo "Using profile: $PROFILE_FLAG"
fi

# Install Conan dependencies
echo "Installing Conan dependencies..."
conan install . --output-folder=$BUILD_DIR --build=missing $PROFILE_FLAG

# Configure and build the project
echo "Configuring and building the project..."
conan build . --output-folder=$BUILD_DIR $PROFILE_FLAG

# Move into the build directory
cd $BUILD_DIR

# Execute based on the action
if [ "$ACTION" = "test" ]; then
    # Run tests
    echo "Running tests..."
    ctest --verbose
elif [ "$ACTION" = "run" ]; then
    # Run the main application
    echo "Running the main application..."
    ./src/{project_name}
else
    echo "Invalid action: $ACTION. Use 'run' or 'test'."
    exit 1
fi
"""

    main_cpp_content = """#include <iostream>
#include <fmt/core.h>

int main() {
    fmt::print("Hello, {}!", "world");
    return 0;
}
"""

    cmake_src_content = """
add_executable({project_name} main.cpp)
target_include_directories({project_name} PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries({project_name} fmt::fmt)
"""

    cmake_tests_content = """
add_executable({project_name}_tests test_main.cpp)
target_link_libraries({project_name}_tests GTest::gtest GTest::gtest_main)
include(GoogleTest)
gtest_discover_tests({project_name}_tests)
"""

    test_main_content = """
#include <gtest/gtest.h>

TEST(SampleTest, Placeholder) {
    EXPECT_EQ(1 + 1, 2);
}
"""

    default_profile_content = """# Default Conan profile for {project_name}
# Customize settings, options, and tool_requires as needed
# Run 'conan profile detect' to auto-detect your system settings

[settings]
# Uncomment and adjust based on your system:
# os=Linux
# arch=x86_64
# compiler=gcc
# compiler.version=11
# compiler.libcxx=libstdc++11
# build_type=Release

[options]
# Package-specific options can be set here
# Example: mypackage/*:shared=True

[tool_requires]
# Build tools required for this profile
# Example: cmake/3.25.0

[conf]
# Configuration options
# Example: tools.build:jobs=4
"""

    # Class name must be valid Python identifier (underscores only, no hyphens)
    project_name_class = project_name.replace("-", "_")

    # Create and write files (use replace to avoid format injection from user input)
    def subst(txt):
        return (
            txt.replace("{project_name_class}", project_name_class)
            .replace("{project_name}", project_name)
            .replace("{license}", license)
            .replace("{author}", author)
            .replace("{url}", url)
            .replace("{description}", description)
        )

    files = {
        os.path.join(project_root, "conanfile.py"): subst(conanfile_content),
        os.path.join(project_root, "CMakeLists.txt"): subst(cmakelists_content),
        os.path.join(scripts_dir, "build.sh"): subst(build_script_content),
        os.path.join(src_dir, "main.cpp"): subst(main_cpp_content),
        os.path.join(src_dir, "CMakeLists.txt"): subst(cmake_src_content),
        os.path.join(tests_dir, "CMakeLists.txt"): subst(cmake_tests_content),
        os.path.join(tests_dir, "test_main.cpp"): subst(test_main_content),
        os.path.join(profiles_dir, "default"): subst(default_profile_content),
    }

    for file_path, content in files.items():
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w") as f:
            f.write(content)

    # Make build script executable
    os.chmod(os.path.join(scripts_dir, "build.sh"), 0o755)
    print(f"C++ project '{project_name}' has been created successfully!")

def _prompt_until_valid(prompt, validator=None, error_msg=None):
    """Prompt user until valid input is provided."""
    while True:
        value = input(prompt).strip()
        if validator:
            try:
                validator(value)
                return value
            except ValueError as e:
                if error_msg:
                    print(f"Error: {error_msg}")
                else:
                    print(f"Error: {e}")
                continue
        return value if value else None


if __name__ == "__main__":
    print("Conan 2 Project Generator")
    print("=" * 40)
    
    project_name = _prompt_until_valid(
        "Enter project name: ",
        validator=_validate_project_name,
        error_msg="Project name must be alphanumeric with only underscores or hyphens"
    )
    
    license = input("Enter license type: ").strip() or "MIT"
    author = input("Enter author name: ").strip() or "Unknown"
    url = input("Enter project URL: ").strip() or "https://example.com"
    description = input("Enter project description: ").strip() or "A Conan 2 project"
    
    create_project_structure(project_name, license, author, url, description)
