import os

def create_project_structure(project_name, license, author, url, description):
    # Define directory and file structure
    project_root = os.path.join(os.getcwd(), project_name)
    src_dir = os.path.join(project_root, "src")
    os.makedirs(src_dir, exist_ok=True)

    # Template contents
    conanfile_content = """from conan import ConanFile
from conan.tools.cmake import CMake, CMakeToolchain, CMakeDeps

class {project_name}Conan(ConanFile):
    name = "{project_name}"
    version = "1.0"
    license = "{license}"
    author = "{author}"
    url = "{url}"
    description = "{description}"
    topics = ("fmt", "example", "conan")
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
        self.cpp_info.libs = ["{project_name}"]
"""

    cmakelists_content = """cmake_minimum_required(VERSION 3.15)
project({project_name})

# Use C++17 standard
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED True)
find_package(fmt REQUIRED)

# Add Conan dependencies
enable_testing()
add_subdirectory(src)
"""

    build_script_content = """

# Ensure the script is executed with a valid argument
if [ -z "$1" ]; then
    echo "Usage: $0 srun|test"
    exit 1
fi

# Define the build directory
BUILD_DIR="build"

# Create the build directory if it doesn't exist
mkdir -p $BUILD_DIR

# Install Conan dependencies
echo "Installing Conan dependencies..."
conan install . --output-folder=$BUILD_DIR --build=missing

# Configure and build the project
echo "Configuring and building the project..."
conan build . --output-folder=$BUILD_DIR

# Move into the build directory
cd $BUILD_DIR

# Execute based on the first argument
if [ "$1" = "test" ]; then
    # Run tests
    echo "Running tests..."
    ctest --verbose
elif [ "$1" = "run" ]; then
    # Run the main application
    echo "Running the main application..."
    ./build/src/{project_name}
else
    echo "Invalid argument: $1. Use 'run' or 'test'."
    exit 1
fi
"""

    main_cpp_content = """#include <iostream>
#include <fmt/core.h>

int main() {{
    fmt::print("Hello, {{}}!", "world");
    return 0;
}}
"""

    cmake_src_content = """

# Add a library target for the core code
add_library({project_name} main.cpp)

# Include directories for the core library
target_include_directories({project_name} PUBLIC ${{CMAKE_SOURCE_DIR}}/src)

# Link fmt library
target_link_libraries({project_name} fmt::fmt)

add_executable({project_name} main.cpp)
        
"""

    # Create and write files
    files = {
        os.path.join(project_root, "conanfile.py"): conanfile_content,
        os.path.join(project_root, "CMakeLists.txt"): cmakelists_content,
        os.path.join(project_root, "build.sh"): build_script_content,
        os.path.join(src_dir, "main.cpp"): main_cpp_content,
        os.path.join(src_dir, "CMakeLists.txt"): cmake_src_content,
    }

    for file_path, content in files.items():
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w") as f:
            f.write(content.format(project_name=project_name, license=license, author=author, url=url, description=description))

    # Make build script executable
    os.chmod(os.path.join(project_root, "build.sh"), 0o755)
    print(f"C++ project '{project_name}' has been created successfully!")

if __name__ == "__main__":
    project_name = input("Enter project name: ")
    license = input("Enter license type: ")
    author = input("Enter author name: ")
    url = input("Enter project URL: ")
    description = input("Enter project description: ")
    create_project_structure(project_name, license, author, url, description)
