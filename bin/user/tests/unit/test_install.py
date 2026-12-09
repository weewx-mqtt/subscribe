#    Copyright (c) 2026 Rich Bell <bellrichm@gmail.com>
#
#    See the file LICENSE.txt for your full rights.
#

# pylint: disable=missing-module-docstring, missing-class-docstring, missing-function-docstring

import importlib.util
import os
import sys
import types

import mock

import helpers

import test_weewx_stubs
from test_weewx_stubs import BaseTestClass
# setup stubs before importing MQTTSubscribe
test_weewx_stubs.setup_stubs()

import user.mqttsubscribe

INSTALL_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', 'install.py'))


def load_installer():
    """ Load install.py, which is not a module on the path.

    The stubbed weecfg is not a package, so give install.py a real
    ExtensionInstaller to subclass.
    """
    weecfg_extension = types.ModuleType('weecfg.extension')
    weecfg_extension.ExtensionInstaller = dict
    with mock.patch.dict(sys.modules, {'weecfg.extension': weecfg_extension}):
        spec = importlib.util.spec_from_file_location('mqttsubscribe_install', INSTALL_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


class TestInstallConfig(BaseTestClass):
    def setUp(self):
        super().setUp()
        self.install = load_installer()

    def test_the_version_matches_the_module(self):
        self.assertEqual(self.install.VERSION, user.mqttsubscribe.VERSION)


if __name__ == '__main__':
    helpers.run_tests()
