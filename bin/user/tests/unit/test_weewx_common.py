#
#    Copyright (c) 2026 Rich Bell <bellrichm@gmail.com>
#
#    See the file LICENSE.txt for your full rights.
#

""" Tests for the generic shared configuration validation core. """

# pylint: disable=missing-module-docstring, missing-class-docstring, missing-function-docstring, invalid-name

import argparse
import contextlib
import io
import os
import tempfile
import unittest

import configobj

from user.weewx_common import Configurator, validate_config, apply_stop_on_validation_errors


SPEC = ["x = string(default='d')"]


class FakeValidator:  # pylint: disable=too-few-public-methods
    """ A minimal stand-in for an extension's ConfigValidator. """

    def validate_section(self, section_name, section, *, error_msgs, warn_msgs):
        """ Report a bogus option, when the section carries one. """
        for key in section:
            if key == 'bogus':
                error_msgs.append(f"Unknown option, {section_name}-bogus.")


class TestValidateConfig(unittest.TestCase):
    def test_unknown_option_is_an_error(self):
        error_msgs = []
        validate_config('MQTTSubscribeService', '', configobj.ConfigObj(['nope = 1']),
                        section_configspec=configobj.ConfigObj(SPEC),
                        section_deprecated_options={}, error_msgs=error_msgs, warn_msgs=[])
        self.assertEqual(error_msgs, ['Unknown option, MQTTSubscribeService-nope.'])

    def test_required_sentinel_is_an_error(self):
        error_msgs = []
        validate_config('MQTTSubscribeService', '', configobj.ConfigObj(['x = REPLACE_ME']),
                        section_configspec=configobj.ConfigObj(SPEC),
                        section_deprecated_options={}, error_msgs=error_msgs, warn_msgs=[])
        self.assertEqual(error_msgs, ['A value is required for MQTTSubscribeService-x.'])

    def test_deprecated_error_is_an_error_and_warn_is_a_warn(self):
        error_msgs = []
        warn_msgs = []
        deprecated = {'old': {'deprecated_severity': 'ERROR', 'deprecated_msg': "'old' is deprecated."}}
        validate_config('MQTTSubscribeService', '', configobj.ConfigObj(['old = 1']),
                        section_configspec=configobj.ConfigObj(SPEC),
                        section_deprecated_options=deprecated, error_msgs=error_msgs, warn_msgs=warn_msgs)
        self.assertEqual(error_msgs, ["'old' is deprecated."])

        deprecated = {'old': {'deprecated_severity': 'WARN', 'deprecated_msg': "'old' is deprecated."}}
        warn_msgs = []
        validate_config('MQTTSubscribeService', '', configobj.ConfigObj(['old = 1']),
                        section_configspec=configobj.ConfigObj(SPEC),
                        section_deprecated_options=deprecated, error_msgs=error_msgs, warn_msgs=warn_msgs)
        self.assertEqual(warn_msgs, ["'old' is deprecated."])


class TestApplyStopOnValidationErrors(unittest.TestCase):
    def test_no_errors_no_raise(self):
        errors = []
        apply_stop_on_validation_errors(config={}, error_msgs=errors, read=lambda c: True)
        self.assertEqual(errors, [])

    def test_stop_true_raises(self):
        with self.assertRaises(ValueError):
            apply_stop_on_validation_errors(config={}, error_msgs=['boom'], read=lambda c: True)

    def test_stop_false_reports(self):
        reported = []
        apply_stop_on_validation_errors(config={}, error_msgs=['boom'], read=lambda c: False, on_error=reported.append)
        self.assertEqual(reported, ['boom'])


class FakeOptions:  # pylint: disable=too-many-instance-attributes
    """ A minimal stand-in for the argparse namespace the configurator consumes. """

    def __init__(self, **overrides):
        defaults = {
            'type': None,
            'create_example': None,
            'export': None,
            'print_configspec': None,
            'enable': None,
            'validate': None,
            'no_backup': None,
            'add_from': None,
            'remove': None,
            'replace_with': None,
            'update_from': None,
            'top_level': None,
            'output': None,
            'conf': None,
        }
        defaults.update(overrides)
        self.type = defaults['type']
        self.create_example = defaults['create_example']
        self.export = defaults['export']
        self.print_configspec = defaults['print_configspec']
        self.enable = defaults['enable']
        self.validate = defaults['validate']
        self.no_backup = defaults['no_backup']
        self.add_from = defaults['add_from']
        self.remove = defaults['remove']
        self.replace_with = defaults['replace_with']
        self.update_from = defaults['update_from']
        self.top_level = defaults['top_level']
        self.output = defaults['output']
        self.conf = defaults['conf']


class TestConfigurator(unittest.TestCase):
    # pylint: disable=consider-using-with

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp_dir.cleanup)
        self.parser = argparse.ArgumentParser()

    def _write(self, name, contents):
        path = os.path.join(self.tmp_dir.name, name)
        with open(path, 'w', encoding='utf-8') as file:
            file.write(contents)
        return path

    def _build(self, options, section='FakeSection', config_spec=None, default_config=None):
        return Configurator(self.parser,
                            options,
                            section=section,
                            config_spec=config_spec,
                            default_config=default_config,
                            validate_section=FakeValidator().validate_section)

    def test_build_parser_adds_the_configure_command(self):
        parser = Configurator.build_parser()

        self.assertIsNotNone(parser)

    def test_create_example_writes_the_default_config(self):
        default_config = configobj.ConfigObj({'FakeSection': {'keep': 'me'}})
        example_path = os.path.join(self.tmp_dir.name, 'example.conf')
        default_config.filename = example_path
        options = FakeOptions(create_example=example_path, conf=self._write('weewx.conf', '[FakeSection]\n    keep = me\n'))

        configurator = self._build(options, default_config=default_config)

        self.assertEqual(configurator.run(options), 0)
        self.assertTrue(os.path.exists(example_path))

    def test_print_configspec_writes_the_spec_not_the_example(self):
        config_spec = configobj.ConfigObj({'FakeSection': {'spec_only': 'value'}})
        default_config = configobj.ConfigObj({'FakeSection': {'example_only': 'value'}})
        spec_path = os.path.join(self.tmp_dir.name, 'spec.conf')
        options = FakeOptions(print_configspec=spec_path, conf=self._write('weewx.conf', '[FakeSection]\n    keep = me\n'))

        configurator = self._build(options, config_spec=config_spec, default_config=default_config)

        self.assertEqual(configurator.run(options), 0)
        with open(spec_path, encoding='utf-8') as file_object:
            contents = file_object.read()
        self.assertIn('spec_only', contents)
        self.assertNotIn('example_only', contents)

    def test_create_example_from_a_parser_without_the_action_options(self):
        # A create-example-only namespace has no conf, export or validate attribute; the shared
        # actions must not touch the options they do not have.
        parser = argparse.ArgumentParser()
        parser.add_argument('--create-example')
        default_config = configobj.ConfigObj({'FakeSection': {'keep': 'me'}})
        example_path = os.path.join(self.tmp_dir.name, 'example.conf')
        options = parser.parse_args(['--create-example', example_path])

        configurator = Configurator(parser,
                                    options,
                                    section='FakeSection',
                                    default_config=default_config,
                                    validate_section=FakeValidator().validate_section)

        self.assertEqual(configurator.run(), 0)
        self.assertTrue(os.path.exists(example_path))

    def test_a_local_conf_flag_name_still_binds_the_shared_attribute(self):
        parser = argparse.ArgumentParser()
        Configurator.add_common_options(parser, conf_option='--config', conf_required=False)
        conf_path = self._write('weewx.conf', '[FakeSection]\n    keep = me\n')
        options = parser.parse_args(['--config', conf_path, '--validate'])

        self.assertEqual(options.conf, conf_path)
        configurator = self._build(options)

        self.assertEqual(configurator.run(options, out=io.StringIO()), 0)

    def test_export_writes_only_the_section(self):
        conf_path = self._write('weewx.conf', '[FakeSection]\n    keep = me\n\n[OtherSection]\n    skip = me\n')
        export_path = os.path.join(self.tmp_dir.name, 'exported.conf')
        options = FakeOptions(export=export_path, conf=conf_path)

        configurator = self._build(options)

        self.assertEqual(configurator.run(options), 0)
        exported = configobj.ConfigObj(export_path, encoding='utf-8')
        self.assertEqual(exported.sections, ['FakeSection'])
        self.assertEqual(exported['FakeSection']['keep'], 'me')

    def test_missing_section_is_a_clean_error(self):
        options = FakeOptions(validate=True, conf=self._write('weewx.conf', '[OtherSection]\n    keep = me\n'))
        stderr = io.StringIO()

        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit):
            self._build(options)

        self.assertIn("Section 'FakeSection' not found", stderr.getvalue())

    def test_enable_without_a_type_subcommand(self):
        parser = argparse.ArgumentParser()
        Configurator.add_common_options(parser, enable_option=True)
        conf_path = self._write('weewx.conf', '[FakeSection]\n    keep = me\n')
        options = parser.parse_args(['--conf', conf_path, '--enable', 'false'])

        configurator = self._build(options)

        self.assertEqual(configurator.run(options), 0)
        written = configobj.ConfigObj(conf_path, encoding='utf-8')
        self.assertEqual(written['FakeSection']['enable'], 'False')

    def test_validate_is_clean(self):
        options = FakeOptions(validate=True, conf=self._write('weewx.conf', '[FakeSection]\n    keep = me\n'))

        configurator = self._build(options)

        self.assertEqual(configurator.run(options, out=io.StringIO()), 0)

    def test_validate_reports_errors_and_exits_one(self):
        options = FakeOptions(validate=True, conf=self._write('weewx.conf', '[FakeSection]\n    bogus = 1\n'))

        configurator = self._build(options)

        self.assertEqual(configurator.run(options, out=io.StringIO()), 1)

    def test_export_writes_the_section(self):
        options = FakeOptions(conf=self._write('weewx.conf', '[FakeSection]\n    keep = me\n'),
                              export=os.path.join(self.tmp_dir.name, 'export.conf'))

        configurator = self._build(options)

        self.assertEqual(configurator.run(options, out=io.StringIO()), 0)
        self.assertTrue(os.path.exists(os.path.join(self.tmp_dir.name, 'export.conf')))

    def test_update_from_merges_into_the_section(self):
        options = FakeOptions(conf=self._write('weewx.conf', '[FakeSection]\n    keep = me\n'),
                              update_from=self._write('update.conf', '[FakeSection]\n    keep = new\n'))

        configurator = self._build(options)

        self.assertEqual(configurator.run(options, out=io.StringIO()), 0)
        self.assertIn('keep', configurator.config_dict['FakeSection'])


if __name__ == '__main__':
    unittest.main()
