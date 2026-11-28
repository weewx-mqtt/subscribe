#
#    Copyright (c) 2026 Rich Bell <bellrichm@gmail.com>
#
#    See the file LICENSE.txt for your full rights.
#
""" Generic, structure-only configuration validation.

Reusable core extracted from MQTTSubscribeConfiguration. Checks a configobj
section tree against a configobj 'configspec' known-keys tree plus a
deprecated-options map, accumulating error_msgs/warn_msgs. No value/type
checking, no defaults merging, no MQTTSubscribe-specific knowledge.
"""

# pylint: disable=too-few-public-methods


class ConfigValidator():
    """ Reusable structural configuration validator. """

    @staticmethod
    def _log_deprecated_option(option, section_deprecated_options, error_msgs, warn_msgs):
        if section_deprecated_options[option]['deprecated_severity'] == 'WARN':
            warn_msgs.append(section_deprecated_options[option]['deprecated_msg'])
        else:
            error_msgs.append(section_deprecated_options[option]['deprecated_msg'])

    def _check_items(self, key, value, hierarchy, *, section_configspec, section_deprecated_options, error_msgs, warn_msgs):
        # pylint: disable=too-many-arguments
        if key not in section_configspec:
            if key in section_deprecated_options and 'deprecated_msg' in section_deprecated_options[key]:
                self._log_deprecated_option(key, section_deprecated_options, error_msgs, warn_msgs)
            else:
                error_msgs.append(f"Unknown option, {hierarchy}{key}.")
        elif value == 'REPLACE_ME':
            error_msgs.append(f"A value is required for {hierarchy}{key}.")
        elif key in section_deprecated_options and 'deprecated_msg' in section_deprecated_options[key]:
            self._log_deprecated_option(key, section_deprecated_options, error_msgs, warn_msgs)
