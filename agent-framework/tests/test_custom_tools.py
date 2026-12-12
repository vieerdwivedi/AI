import sys
import unittest
from pathlib import Path

FRAMEWORK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FRAMEWORK))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import ToolsConfig
from test_framework import Base  # noqa: E402
from tools import build_registry


class CustomToolTests(Base):
    def registry(self, body, enabled="hello", module=None, workspace=None):
        mod = self.tmp / "ct.py"
        mod.write_text(body)
        cfg = ToolsConfig(enabled=enabled, workspace=str(workspace or self.tmp / "ws"),
                          custom_module=str(module or mod))
        return build_registry(cfg, self.tmp)

    def test_register_with_one_argument_still_works(self):
        reg = self.registry('def register(registry):\n'
                            '    @registry.register("hello", "Say hi.", {"name": "who"})\n'
                            '    def hello(name): return f"hi {name}"\n')
        self.assertEqual(reg.call("hello", {"name": "Ana"}), "hi Ana")
        self.assertEqual(reg.names, ["hello"])

    def test_register_with_workspace_argument_receives_the_sandbox_folder(self):
        reg = self.registry('def register(registry, workspace):\n'
                            '    @registry.register("hello", "Where am I?")\n'
                            '    def hello(): return str(workspace)\n')
        self.assertEqual(reg.call("hello", {}), str(self.tmp / "ws"))

    def test_relative_paths_resolve_from_the_project_root(self):
        (self.tmp / "tools").mkdir()
        (self.tmp / "tools" / "t.py").write_text(
            'def register(registry, workspace):\n'
            '    @registry.register("hello", "x")\n'
            '    def hello(): return workspace.name\n')
        cfg = ToolsConfig(enabled="hello", workspace="work", custom_module="tools/t.py")
        reg = build_registry(cfg, self.tmp)
        self.assertEqual(reg.call("hello", {}), "work")

    def test_only_enabled_tools_are_exposed(self):
        body = ('def register(registry):\n'
                '    @registry.register("a", "A")\n    def a(): return "a"\n'
                '    @registry.register("b", "B")\n    def b(): return "b"\n')
        self.assertEqual(self.registry(body, enabled="a, current_time").names, ["current_time", "a"])

    def test_missing_module_file_is_a_clean_import_error(self):
        with self.assertRaisesRegex(ImportError, "not found"):
            self.registry("", module=self.tmp / "nope.py")

    def test_module_without_register_is_a_clean_import_error(self):
        with self.assertRaisesRegex(ImportError, "must define register"):
            self.registry("x = 1\n")

    def test_broken_module_is_a_clean_import_error(self):
        with self.assertRaisesRegex(ImportError, "could not load custom tools"):
            self.registry("def register(registry:\n")  # syntax error
        with self.assertRaisesRegex(ImportError, "NameError"):
            self.registry("undefined_name\ndef register(registry): pass\n")

    def test_enabling_an_unknown_tool_is_a_value_error(self):
        with self.assertRaisesRegex(ValueError, "unknown tools: ghost"):
            self.registry("def register(registry): pass\n", enabled="ghost")


if __name__ == "__main__":
    unittest.main()
