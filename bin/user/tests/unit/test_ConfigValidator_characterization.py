#
#    Copyright (c) 2026 Rich Bell <bellrichm@gmail.com>
#
#    See the file LICENSE.txt for your full rights.
#

""" Characterization tests pinning current MQTTSubscribeConfiguration.validate output.

These tests capture today's exact error_msgs/warn_msgs so the layer-1 validation logic can be
extracted into a reusable core (ConfigValidator) without changing behavior. They intentionally
assert current behavior, not necessarily 'correct' behavior.
"""

import helpers

import configobj

import test_weewx_stubs
from test_weewx_stubs import BaseTestClass
# setup stubs before importing MQTTSubscribe
test_weewx_stubs.setup_stubs()

from user.mqttsubscribe import MQTTSubscribeConfiguration, CONFIG_SPEC_TEXT
from user.config_validate import ConfigValidator, apply_value_type_validation


def full_spec():
    """ The full parsed CONFIG_SPEC_TEXT. """
    return configobj.ConfigObj(CONFIG_SPEC_TEXT.splitlines())


class TestStructuralValidationCharacterization(BaseTestClass):
    # pylint: disable=missing-function-docstring

    def _validate(self, user_text, *, parent='MQTTSubscribe', root='MQTTSubscribe',
                  section_configspec=None, section_deprecated_options=None, section=None):
        spec = full_spec()
        if section_configspec is None:
            section_configspec = spec['MQTTSubscribe']
        if section_deprecated_options is None:
            section_deprecated_options = MQTTSubscribeConfiguration.deprecated_options
        if section is None:
            cfg = configobj.ConfigObj(user_text.splitlines())
            section = cfg[root] if root in cfg else cfg

        error_msgs = []
        warn_msgs = []
        MQTTSubscribeConfiguration(None).validate(parent,
                                                  "",
                                                  section,
                                                  section_configspec=section_configspec,
                                                  section_deprecated_options=section_deprecated_options,
                                                  error_msgs=error_msgs,
                                                  warn_msgs=warn_msgs)
        return error_msgs, warn_msgs

    # ---- known / unknown -------------------------------------------------

    def test_minimal_known_config_has_no_messages(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    host = localhost
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, [])
        self.assertEqual(warn_msgs, [])

    def test_unknown_scalar_option(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    no_such_option = 1
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, ['Unknown option, MQTTSubscribe-no_such_option.'])
        self.assertEqual(warn_msgs, [])

    def test_unknown_scalar_option_nested_hierarchy(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            no_such_field_opt = 1
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, ['Unknown option, MQTTSubscribe-topics-t-no_such_field_opt.'])
        self.assertEqual(warn_msgs, [])

    def test_unknown_subsection(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[no_such_section]]
        x = 1
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, ['Unknown option, MQTTSubscribe-no_such_section.'])
        self.assertEqual(warn_msgs, [])

    def test_unknown_message_option(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
                no_such = 1
''')
        self.assertEqual(error_msgs, ['Unknown option, MQTTSubscribe-topics-t-message-no_such.'])
        self.assertEqual(warn_msgs, [])

    def test_no_type_or_value_checking(self):
        # structure-only: nonsense values in known keys are NOT reported here
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    port = not_a_number
    keepalive = -5
    [[topics]]
        [[[t]]]
            qos = banana
            [[[[message]]]]
                type = not_a_type
''')
        self.assertEqual(error_msgs, [])
        self.assertEqual(warn_msgs, [])

    # ---- REPLACE_ME ------------------------------------------------------

    def test_replace_me_scalar_value_requires_value(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    host = REPLACE_ME
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, ['A value is required for MQTTSubscribe-host.'])
        self.assertEqual(warn_msgs, [])

    def test_replace_me_message_type_requires_value(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = REPLACE_ME
''')
        self.assertEqual(error_msgs, ['A value is required for MQTTSubscribe-topics-t-message-type.'])
        self.assertEqual(warn_msgs, [])

    def test_replace_me_field_name_requires_value(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            [[[[f]]]]
                name = REPLACE_ME
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, ['A value is required for MQTTSubscribe-topics-t-f-name.'])
        self.assertEqual(warn_msgs, [])

    def test_replace_me_subsection_requires_value(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[REPLACE_ME]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, ['A value is required for MQTTSubscribe-topics-REPLACE_ME.'])
        self.assertEqual(warn_msgs, [])

    def test_replace_me_template_accepts_arbitrary_names(self):
        # REPLACE_ME in the spec is a template; arbitrary topic/field/subfield names are known
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[anything_goes]]]
            [[[[also_anything]]]]
                conversion_type = float
                [[[[[subfields]]]]]
                    [[[[[[sub_anything]]]]]]
                        name = a
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, [])
        self.assertEqual(warn_msgs, [])

    # ---- deprecated ------------------------------------------------------

    def test_deprecated_log_warn(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    log = true
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, [])
        self.assertEqual(warn_msgs, ["'log' is deprecated, use 'log_mqtt'."])

    def test_deprecated_overlap_error(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    overlap = 1
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, ["'overlap' is deprecated, use 'adjust_start_time'."])
        self.assertEqual(warn_msgs, [])

    def test_deprecated_topic_error(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    topic = foo
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, ["'topic' is deprecated, use '[[topics]][[[topic name]]]'."])
        self.assertEqual(warn_msgs, [])

    def test_deprecated_archive_field_cache_error(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    archive_field_cache = true
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs,
                         ["'archive_field_cache' is deprecated, use '[[topics]][[[topic name]]][[[[field name]]]]'."])
        self.assertEqual(warn_msgs, [])

    def test_deprecated_key_not_in_spec_is_accepted(self):
        # 'overlap'/'topic'/'archive_field_cache' are not in CONFIG_SPEC_TEXT but are accepted via deprecated_options
        spec = full_spec()
        self.assertNotIn('overlap', spec['MQTTSubscribe'])
        error_msgs, _warn_msgs = self._validate('''
[MQTTSubscribe]
    overlap = 1
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, ["'overlap' is deprecated, use 'adjust_start_time'."])

    # ---- deprecated message_callback ------------------------------------

    def test_deprecated_message_callback_section_warn(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[message_callback]]
        type = json
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, [])
        self.assertEqual(warn_msgs,
                         ["'[[message_callback]]' is deprecated, use '[[topics]][[[message]]]'.\n"
                          "See https://weewx-mqtt.github.io/subscribe/common-options/topics."])

    def test_deprecated_message_callback_child_contains_total_error(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[message_callback]]
        type = json
        contains_total = true
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs,
                         ["'contains_total' is deprecated, use '[[topics]][[[topic name]]][[[[field name]]]]' "
                          "contains_total setting."])
        self.assertEqual(warn_msgs,
                         ["'[[message_callback]]' is deprecated, use '[[topics]][[[message]]]'.\n"
                          "See https://weewx-mqtt.github.io/subscribe/common-options/topics."])

    def test_deprecated_message_callback_children_errors(self):
        error_msgs, _warn_msgs = self._validate('''
[MQTTSubscribe]
    [[message_callback]]
        type = json
        full_topic_fieldname = true
        label_map = foo
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs,
                         ["'full_topic_fieldname' is deprecated, use '[[topics]][[[topic name]]][[[[field name]]]]'.",
                          "'label_map' is deprecated, use '[[topics]][[[topic name]]][[[[field name]]]]' name setting."])

    # ---- topic-as-field fallback ----------------------------------------

    def test_topic_as_field_name_qos_no_errors(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            qos = 0
            name = foo
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, [])
        self.assertEqual(warn_msgs, [])

    def test_topic_as_field_without_message_no_errors(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            qos = 0
            name = foo
''')
        self.assertEqual(error_msgs, [])
        self.assertEqual(warn_msgs, [])

    def test_topic_as_field_name_with_field_subsection_is_unknown(self):
        # 'name' at topic level is only valid in the topic-as-field fallback; with a field subsection it is unknown
        error_msgs, _warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            qos = 0
            name = foo
            [[[[f]]]]
                name = x
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, ['Unknown option, MQTTSubscribe-topics-t-name.'])

    def test_topic_with_message_sibling_uses_topic_as_field_spec(self):
        # a single 'message' sibling still lands in the topic-as-field branch; unknown field opt still caught
        error_msgs, _warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            no_such_field_opt = 1
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, ['Unknown option, MQTTSubscribe-topics-t-no_such_field_opt.'])

    def test_deprecated_use_topic_as_fieldname_warn(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            qos = 0
            use_topic_as_fieldname = true
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, [])
        self.assertEqual(warn_msgs, ["'use_topic_as_fieldname' option is no longer needed and can be removed."])

    # ---- subfields -------------------------------------------------------

    def test_subfields_known_field_options_no_errors(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            [[[[f]]]]
                conversion_type = float
                [[[[[subfields]]]]]
                    [[[[[[s1]]]]]]
                        name = a
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, [])
        self.assertEqual(warn_msgs, [])

    def test_subfield_deprecated_label_map_error(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            [[[[f]]]]
                [[[[[subfields]]]]]
                    [[[[[[s1]]]]]]
                        name = a
                        label_map = foo
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, ["'label_map' is deprecated, use '[[topics]][[[topic name]]][[[[field name]]]]' name setting."])
        self.assertEqual(warn_msgs, [])

    # ---- message section -------------------------------------------------

    def test_callback_config_name_renamed_message_section(self):
        # B3-3: per-topic callback_config_name=foo; [[[[foo]]]] is the message section, validated as message
        error_msgs, _w = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            callback_config_name = foo
            [[[[foo]]]]
                type = json
''')
        self.assertEqual(error_msgs, [])

    def test_callback_config_name_renamed_but_message_still_ok_structurally(self):
        # structurally OK, but runtime TopicManager would read 'foo', not 'message' (MessageCallbackProvider 49001 later)
        error_msgs, _w = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            callback_config_name = foo
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, [])

    def test_topics_level_callback_config_name_inherited(self):
        # B3-4b: [[topics]]-level callback_config_name applies to topics; renamed message section validated
        error_msgs, _w = self._validate('''
[MQTTSubscribe]
    [[topics]]
        callback_config_name = foo
        [[[t]]]
            [[[[foo]]]]
                type = json
''')
        self.assertEqual(error_msgs, [])

    def test_weewx_subsection_is_carved_out(self):
        # [[weewx]] is read at runtime and checked semantically by ManageWeewxConfig; not 'unknown'
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[weewx]]
        [[[observations]]]
            myobs = mygroup
        [[[units]]]
            [[[[foo]]]]
                unit_system = us
                group = g
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, [])
        self.assertEqual(warn_msgs, [])

    def test_message_subsection_of_topic_not_treated_as_topic(self):
        # a topic's [[[[message]]]] is not a field; it is validated against the message spec
        error_msgs, _warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, [])

    # ---- logging.throttle ------------------------------------------------

    def test_logging_throttle_known_no_errors(self):
        error_msgs, warn_msgs = self._validate('''
[MQTTSubscribe]
    [[logging]]
        [[[throttle]]]
            [[[[category]]]]
                [[[[[ALL]]]]]
                    max = 5
                    duration = 60
                [[[[[ERROR]]]]]
                    max = 5
                    duration = 60
                [[[[[INFO]]]]]
                    max = 5
                    duration = 60
                [[[[[DEBUG]]]]]
                    max = 5
                    duration = 60
                [[[[[TRACE]]]]]
                    max = 5
                    duration = 60
            [[[[messages]]]]
                [[[[[foo]]]]]
                    max = 1
                    duration = 2
    [[topics]]
        [[[t]]]
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, [])
        self.assertEqual(warn_msgs, [])

    # ---- hierarchy / parent ---------------------------------------------

    def test_hierarchy_string_shape(self):
        error_msgs, _warn_msgs = self._validate('''
[MQTTSubscribe]
    [[topics]]
        [[[t]]]
            [[[[f]]]]
                nope = 1
            [[[[message]]]]
                type = json
''')
        self.assertEqual(error_msgs, ['Unknown option, MQTTSubscribe-topics-t-f-nope.'])

    def test_parent_is_prefix_of_hierarchy(self):
        section = configobj.ConfigObj('nope = 1'.splitlines())
        error_msgs, _warn_msgs = self._validate(None, parent='MQTTSubscribeService', section=section)
        self.assertEqual(error_msgs, ['Unknown option, MQTTSubscribeService-nope.'])


class TestValueTypeValidation(BaseTestClass):
    def test_apply_value_type_validation_additional_layer(self):
        section = configobj.ConfigObj(['port = 99999', 'enable = notabool', 'keepalive = abc', 'host = x'])
        error_msgs = []
        apply_value_type_validation(section,
                                    {'port': 'integer(min=1, max=65535)', 'enable': 'boolean',
                                     'keepalive': 'integer(min=0)', 'host': 'string'},
                                    error_msgs=error_msgs, hierarchy='MQTTSubscribe-')
        self.assertEqual(len(error_msgs), 3)
        self.assertTrue(any('MQTTSubscribe-port' in m for m in error_msgs))
        self.assertTrue(any('MQTTSubscribe-enable' in m for m in error_msgs))
        self.assertTrue(any('MQTTSubscribe-keepalive' in m for m in error_msgs))
        self.assertFalse(any('host' in m for m in error_msgs))

    def test_apply_value_type_validation_skips_sentinels_and_unknown(self):
        section = configobj.ConfigObj(['port = REPLACE_ME', 'keepalive = NOT_SET', 'other = 1'])
        error_msgs = []
        apply_value_type_validation(section, {'port': 'integer', 'keepalive': 'integer'}, error_msgs=error_msgs)
        self.assertEqual(error_msgs, [])


class TestReservedSubsectionKey(BaseTestClass):
    def test_override_key_resolves_from_the_section(self):
        validator = ConfigValidator()
        validator.reserved_subsection_name = 'special'
        validator.reserved_subsection_key = 'special_name'
        section = configobj.ConfigObj(['special_name = other'])
        self.assertEqual(validator._resolve_reserved_subsection_name(section), 'other')

    def test_no_override_key_keeps_the_reserved_name(self):
        validator = ConfigValidator()
        validator.reserved_subsection_name = 'special'
        self.assertEqual(validator._resolve_reserved_subsection_name(configobj.ConfigObj()), 'special')

    def test_explicit_default_wins_over_the_class_attribute(self):
        validator = ConfigValidator()
        validator.reserved_subsection_name = 'special'
        self.assertEqual(validator._resolve_reserved_subsection_name(configobj.ConfigObj(), default='per-topic'),
                         'per-topic')


if __name__ == '__main__':
    helpers.run_tests()
