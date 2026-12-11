import plistlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from verify_changdao_upgrade_simulator import phase_runfile


class UpgradeRunfileTests(unittest.TestCase):
    def test_target_does_not_load_the_other_builds_frameworks(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, target = root/"source.xctestrun", root/"legacy.xctestrun"
            app = root/"old"/"DaodejingReader.app"
            runner = "__TESTROOT__/DaodejingReaderUITests-Runner.app"
            app_path = "__TESTROOT__/DaodejingReader.app"
            data = {"DaodejingReaderUITests": {
                "UITargetAppPath": app_path,
                "DependentProductPaths": [app_path, runner],
                "UITargetAppEnvironmentVariables": {
                    "DYLD_FRAMEWORK_PATH": "__TESTROOT__",
                    "DYLD_LIBRARY_PATH": "__TESTROOT__",
                    "__XPC_DYLD_FRAMEWORK_PATH": "__TESTROOT__",
                    "__XPC_DYLD_LIBRARY_PATH": "__TESTROOT__",
                    "KEEP": "target",
                },
                "TestingEnvironmentVariables": {"DYLD_FRAMEWORK_PATH": "__TESTROOT__"},
            }}
            source.write_bytes(plistlib.dumps(data))
            phase_runfile(source, target, "legacy", app)
            result = plistlib.loads(target.read_bytes())["DaodejingReaderUITests"]
            self.assertEqual(result["UITargetAppPath"], str(app))
            self.assertEqual(result["DependentProductPaths"], [str(app), runner])
            self.assertEqual(result["UITargetAppEnvironmentVariables"], {"KEEP": "target"})
            self.assertEqual(result["TestingEnvironmentVariables"]["DYLD_FRAMEWORK_PATH"], "__TESTROOT__")
            self.assertEqual(result["EnvironmentVariables"]["CHANGDAO_UPGRADE_UI_PHASE"], "legacy")
            self.assertEqual(plistlib.loads(source.read_bytes()), data)
