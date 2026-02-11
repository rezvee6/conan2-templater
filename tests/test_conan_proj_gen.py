"""Tests for conan-proj-gen.py."""

import importlib.util
import os
import stat
import tempfile
import unittest
from pathlib import Path

# Load script as module (filename has hyphen)
_script_path = Path(__file__).resolve().parent.parent / "conan-proj-gen.py"
_spec = importlib.util.spec_from_file_location("conan_proj_gen", _script_path)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
_validate_project_name = _mod._validate_project_name
create_project_structure = _mod.create_project_structure


class TestValidateProjectName(unittest.TestCase):
    """Tests for _validate_project_name."""

    def test_valid_names(self):
        for name in ("myapp", "my_app", "my-app", "MyApp42", "a"):
            with self.subTest(name=name):
                _validate_project_name(name)  # no raise

    def test_empty_raises(self):
        with self.assertRaises(ValueError) as ctx:
            _validate_project_name("")
        self.assertIn("empty", str(ctx.exception).lower())

    def test_whitespace_only_raises(self):
        with self.assertRaises(ValueError):
            _validate_project_name("   ")

    def test_path_traversal_raises(self):
        with self.assertRaises(ValueError):
            _validate_project_name("..")
        with self.assertRaises(ValueError):
            _validate_project_name("foo/bar")
        with self.assertRaises(ValueError):
            _validate_project_name("foo\\bar")

    def test_invalid_chars_raise(self):
        for name in ("my app", "my.app", "my@pp", "my#app"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    _validate_project_name(name)


class TestCreateProjectStructure(unittest.TestCase):
    """Tests for create_project_structure."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        if os.path.exists(self.tmpdir):
            shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _run_in_tmp(self, project_name, **kwargs):
        prev = os.getcwd()
        try:
            os.chdir(self.tmpdir)
            create_project_structure(
                project_name,
                license=kwargs.get("license", "MIT"),
                author=kwargs.get("author", "Author"),
                url=kwargs.get("url", "https://example.com"),
                description=kwargs.get("description", "A project"),
            )
        finally:
            os.chdir(prev)

    def test_creates_all_directories_and_files(self):
        self._run_in_tmp("hello")
        root = Path(self.tmpdir) / "hello"
        self.assertTrue(root.is_dir())
        self.assertTrue((root / "src").is_dir())
        self.assertTrue((root / "tests").is_dir())
        self.assertTrue((root / "scripts").is_dir())
        self.assertTrue((root / "profiles").is_dir())

        expected_files = [
            "conanfile.py",
            "CMakeLists.txt",
            "scripts/build.sh",
            "src/main.cpp",
            "src/CMakeLists.txt",
            "tests/CMakeLists.txt",
            "tests/test_main.cpp",
            "profiles/default",
        ]
        for rel in expected_files:
            path = root / rel
            self.assertTrue(path.is_file(), f"Expected file: {rel}")

    def test_project_name_substituted_in_conanfile(self):
        self._run_in_tmp("my_lib")
        conanfile = (Path(self.tmpdir) / "my_lib" / "conanfile.py").read_text()
        self.assertIn("name = \"my_lib\"", conanfile)
        self.assertIn("class my_lib(ConanFile):", conanfile)

    def test_project_name_substituted_in_cmake_and_sources(self):
        self._run_in_tmp("cool_app")
        root = Path(self.tmpdir) / "cool_app"
        cmake = (root / "CMakeLists.txt").read_text()
        self.assertIn("project(cool_app)", cmake)
        src_cmake = (root / "src" / "CMakeLists.txt").read_text()
        self.assertIn("cool_app", src_cmake)
        build_sh = (root / "scripts" / "build.sh").read_text()
        self.assertIn("./src/cool_app", build_sh)

    def test_build_sh_is_executable(self):
        self._run_in_tmp("exe_test")
        path = Path(self.tmpdir) / "exe_test" / "scripts" / "build.sh"
        mode = path.stat().st_mode
        self.assertTrue(bool(mode & stat.S_IXUSR), "scripts/build.sh should be executable")

    def test_metadata_substituted(self):
        self._run_in_tmp(
            "meta",
            license="Apache-2.0",
            author="Jane Doe",
            url="https://github.com/jane/meta",
            description="A cool library",
        )
        conanfile = (Path(self.tmpdir) / "meta" / "conanfile.py").read_text()
        self.assertIn("Apache-2.0", conanfile)
        self.assertIn("Jane Doe", conanfile)
        self.assertIn("https://github.com/jane/meta", conanfile)
        self.assertIn("A cool library", conanfile)

    def test_description_with_braces_does_not_break_substitution(self):
        """User input with braces (e.g. for format()) should not break file generation."""
        self._run_in_tmp(
            "brace_test",
            description="See {url} and {version}",
        )
        conanfile = (Path(self.tmpdir) / "brace_test" / "conanfile.py").read_text()
        self.assertIn("See {url} and {version}", conanfile)

    def test_main_cpp_contains_fmt_hello(self):
        self._run_in_tmp("fmt_hello")
        main = (Path(self.tmpdir) / "fmt_hello" / "src" / "main.cpp").read_text()
        self.assertIn("fmt/core.h", main)
        self.assertIn("fmt::print", main)
        self.assertIn("Hello, {}!", main)

    def test_tests_contain_gtest(self):
        self._run_in_tmp("gtest_demo")
        root = Path(self.tmpdir) / "gtest_demo"
        test_cpp = (root / "tests" / "test_main.cpp").read_text()
        self.assertIn("gtest/gtest.h", test_cpp)
        self.assertIn("TEST(SampleTest", test_cpp)
        tests_cmake = (root / "tests" / "CMakeLists.txt").read_text()
        self.assertIn("gtest", tests_cmake.lower())
        self.assertIn("gtest_discover_tests", tests_cmake)

    def test_strips_project_name(self):
        self._run_in_tmp("  trimmed  ")
        root = Path(self.tmpdir) / "trimmed"
        self.assertTrue(root.is_dir())

    def test_invalid_project_name_raises(self):
        prev = os.getcwd()
        try:
            os.chdir(self.tmpdir)
            with self.assertRaises(ValueError):
                create_project_structure(
                    "bad name",
                    license="MIT",
                    author="A",
                    url="https://x.com",
                    description="D",
                )
        finally:
            os.chdir(prev)

    def test_profile_file_created(self):
        self._run_in_tmp("profile_test")
        root = Path(self.tmpdir) / "profile_test"
        profile = (root / "profiles" / "default").read_text()
        self.assertIn("profile_test", profile)
        self.assertIn("[settings]", profile)
        self.assertIn("# Default Conan profile", profile)

    def test_build_script_supports_profile_option(self):
        self._run_in_tmp("profile_build")
        root = Path(self.tmpdir) / "profile_build"
        build_sh = (root / "scripts" / "build.sh").read_text()
        self.assertIn("--profile", build_sh)
        self.assertIn("PROFILE_FLAG", build_sh)
        self.assertIn("./profiles/", build_sh)


if __name__ == "__main__":
    unittest.main()
