#
#    Copyright (c) 2026 Rich Bell <bellrichm@gmail.com>
#
#    See the file LICENSE.txt for your full rights.
#

""" Tests for the generic shared configuration validation core. """

import unittest

import configobj

from user.weewx_common import validate_config, apply_stop_on_validation_errors


SPEC = ["x = string(default='d')"]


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


if __name__ == '__main__':
    unittest.main()
