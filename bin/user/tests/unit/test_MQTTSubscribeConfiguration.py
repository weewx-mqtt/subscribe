#
#    Copyright (c) 2023-2025 Rich Bell <bellrichm@gmail.com>
#
#    See the file LICENSE.txt for your full rights.
#

import helpers
import unittest

import configobj

import test_weewx_stubs
# setup stubs before importing MQTTSubscribe
test_weewx_stubs.setup_stubs()

import user.mqttsubscribe
from user.mqttsubscribe import MQTTSubscribeConfiguration, CONFIG_SPEC_TEXT


def validate_topic_section(config_text, section, topic_name, use_deprecated=True):
    """ Run _validate_templated_subsection on a topic section and return its messages. """
    error_msgs = []
    warn_msgs = []
    deprecated = (MQTTSubscribeConfiguration.deprecated_options.get('MQTTSubscribe', {})
                  .get('topics', {}).get('REPLACE_ME', {})) if use_deprecated else {}
    SUT = MQTTSubscribeConfiguration(None)
    SUT._validate_templated_subsection(topic_name,
                                       f'{section}-topics-',
                                       configobj.ConfigObj(config_text.splitlines())['topics'][topic_name],
                                       section_configspec=configobj.ConfigObj(
                                           CONFIG_SPEC_TEXT.splitlines())['MQTTSubscribe']['topics']['REPLACE_ME'],
                                       section_deprecated_options=deprecated,
                                       error_msgs=error_msgs,
                                       warn_msgs=warn_msgs)
    return error_msgs, warn_msgs


def validate_auth_config(config_text):
    """ Validate a parsed MQTTSubscribe section and return its messages. """
    section = configobj.ConfigObj(config_text.splitlines())['MQTTSubscribe']
    SUT = MQTTSubscribeConfiguration(None)
    error_msgs = []
    warn_msgs = []
    SUT.validate('MQTTSubscribe', '',
                 section,
                 section_configspec=SUT.config_spec['MQTTSubscribe'],
                 section_deprecated_options=MQTTSubscribeConfiguration.deprecated_options,
                 error_msgs=error_msgs,
                 warn_msgs=warn_msgs)
    return error_msgs, warn_msgs


class TestDefaultConfiguration(unittest.TestCase):
    def test_default_configuration(self):
        # This test ensures that the example config contains the expected options
        self.maxDiff = None

        expected_config = '''# Replace '[MQTTSubscribe]' with '[MQTTSubscribeService]' or '[MQTTSubscribeDriver]'
# For additional information see, https://weewx-mqtt.github.io/subscribe/common-options
[MQTTSubscribe]
    # The driver to use.
    # Only used by the driver.
    driver = user.mqttsubscribe
    
    # Turn the service on and off.
    # Default is true.
    # Only used by the service.
    enable = false
    
    # Controls if validation errors raise an exception (stopping WeeWX from starting) or only logged.
    # Default is false
    stop_on_validation_errors = false
    
    # The binding, loop or archive.
    # Default is loop.
    # Only used by the service.
    binding = loop
    
    # The MQTT server.
    # Default is localhost.
    host = localhost
    
    # Controls the MQTT logging.
    # Default is false.
    log_mqtt = false
    
    # The password for broker authentication.
    # Set both username and password, or neither, unless send_username_without_password is true.
    # Default is unset; leave both unset when the broker allows anonymous access.
    password = ""
    
    # The port to connect to.
    # Default is 1883.
    port = 1883
    
    # The username for broker authentication.
    # Set both username and password, or neither, unless send_username_without_password is true.
    # Default is unset; leave both unset when the broker allows anonymous access.
    username = ""

    # Send the username without a password.
    # Requires a non-empty username and an unset or empty password.
    # For example, some brokers expect an API key in the username field.
    # Default is false.
    send_username_without_password = false
    
    # The time in seconds to wait for a thread to shut down.
    # Default is 10.
    wait_for_thread_shutdown = 10
    
    # The TLS options that are passed to tls_set method of the MQTT client.
    # For additional information see, https://eclipse.org/paho/clients/python/docs/strptime-format-codes
    [[tls]]
        # Turn tls on and off.
        # Default is true.
        enable = false
        
        # Path to the Certificate Authority certificate files that are to be treated as trusted by this client.
        ca_certs = ""
        
        # The PEM encoded client certificate and private keys.
        # Default is None
        certfile = None
        
        # The certificate requirements that the client imposes on the broker.
        # Valid values: none, optional, required
        # Default is required,
        certs_required = required
        
        # The encryption ciphers that are allowable for this connection. Specify None to use the defaults
        # Default is None.
        ciphers = None
        
        # The private keys.
        # Default is None
        keyfile = None
        
        # The version of the SSL/TLS protocol to be used.
        # Valid values: sslv2, sslv23, sslv3, tls, tlsv1, tlsv11, tlsv12.
        # Default is tlsv12.
        tls_version = tlsv12
    
    # For additional information see, https://weewx-mqtt.github.io/subscribe/common-options/topic-name
    [[topics]]
        # Units for MQTT payloads without unit value.
        # Valid values: US, METRIC, METRICWX.
        # For more information see, http://weewx.com/docs/customizing.htm#units
        # Default is US.
        unit_system = US
        
        # The first topic to subscribe to
        # For additional information see, https://weewx-mqtt.github.io/subscribe/common-options/topic-name
        [[[REPLACE_ME]]]
            # When set to false, the topic is not subscribed to.
            # Valid values: True, False
            # Default is True
            subscribe = True
            
            # Sets the default value for all fields in this topic.
            # Setting the value to 'true' "opts out" and the desired fields will need to set 'ignore = false'
            # Valid values: True, False.
            # Default is False.
            ignore = False
            
            # Configuration information about the MQTT message format for this topic
            [[[[message]]]]
                # The format of the MQTT payload.
                # Currently support: individual, json, keyword.
                # Must be specified.
                type = REPLACE_ME
            
            # The incoming field name from MQTT.
            # For additional information see, https://weewx-mqtt.github.io/subscribe/common-options/field-name
            # Use this template for any fields that need to be configured.
            # If no fields need to be configured, remove this section.
            [[[[REPLACE_ME]]]]
                # True if the incoming field should not be processed into WeeWX.
                # Valid values: True, False.
                # Default is  derived from the 'ignore' option at the topic level.
                ignore = False
                
                # True if the incoming data is cumulative.
                # Valid values: True, False.
                # Default is False.
                contains_total = False
                
                # The WeeWX name.
                # Default is the name from MQTT.
                name = REPLACE_ME
        
        # The second topic to subscribe to
        # Use this and the above topic section as a template to configure additional topics.
        # If no additional topics are needed, remove this section
        [[[REPLACE_ME_TOO]]]'''  # noqa: W293, E501 - Need to match example that is created

        SUT = MQTTSubscribeConfiguration(None)

        # self.assertEqual(SUT.default_config.write()[5:], expected_config.split('\n'))
        expected_lines = [line if line.strip() else '' for line in expected_config.split('\n')]
        actual_lines = [line if line.strip() else '' for line in SUT.default_config.write()[5:]]
        self.assertEqual(actual_lines, expected_lines)

    def test_shipped_credentials_are_unset(self):
        spec_section = configobj.ConfigObj(CONFIG_SPEC_TEXT.splitlines())['MQTTSubscribe']
        self.assertEqual(spec_section['username'], '')
        self.assertEqual(spec_section['password'], '')

    def test_A_default_configuration_too_many_options_to_delete(self):
        self.assertAlmostEqualssave_config_spec_text = None

        # This test ensures that the example config contains the expected options
        self.maxDiff = None

        # This is the first key in remove_items in the default_config property
        item_removed = 'archive_interval'

        def set_up(self):
            self.save_config_spec_text = user.mqttsubscribe.CONFIG_SPEC_TEXT
            user.mqttsubscribe.CONFIG_SPEC_TEXT = ''

        def tear_down(self):
            user.mqttsubscribe.CONFIG_SPEC_TEXT = self.save_config_spec_text

        SUT = MQTTSubscribeConfiguration(None)

        set_up(self)
        with self.assertRaises(ValueError) as error:
            SUT.default_config
        tear_down(self)

        self.assertEqual(error.exception.args[0], f"Unable to remove {item_removed}, it is not in the config spec.")


class TestValidateUsernameOnlyAuthentication(unittest.TestCase):
    def test_accepts_missing_password(self):
        error_msgs, warn_msgs = validate_auth_config('''[MQTTSubscribe]
    send_username_without_password = true
    username = station
''')
        self.assertEqual(error_msgs, [])
        self.assertEqual(warn_msgs, [])

    def test_accepts_empty_password(self):
        error_msgs, warn_msgs = validate_auth_config('''[MQTTSubscribe]
    send_username_without_password = true
    username = station
    password =
''')
        self.assertEqual(error_msgs, [])
        self.assertEqual(warn_msgs, [])

    def test_rejects_missing_username(self):
        error_msgs, _warn_msgs = validate_auth_config('''[MQTTSubscribe]
    send_username_without_password = true
''')
        self.assertEqual(error_msgs, [
            'Username-only authentication requires a non-empty username.'
        ])

    def test_rejects_empty_username(self):
        error_msgs, _warn_msgs = validate_auth_config('''[MQTTSubscribe]
    send_username_without_password = true
    username =
''')
        self.assertEqual(error_msgs, [
            'Username-only authentication requires a non-empty username.'
        ])

    def test_rejects_non_empty_password(self):
        error_msgs, _warn_msgs = validate_auth_config('''[MQTTSubscribe]
    send_username_without_password = true
    username = station
    password = secret
''')
        self.assertEqual(error_msgs, [
            'Username-only authentication cannot use a password.'
        ])

    def test_rejects_literal_none_password(self):
        error_msgs, _warn_msgs = validate_auth_config('''[MQTTSubscribe]
    send_username_without_password = true
    username = station
    password = None
''')
        self.assertEqual(error_msgs, [
            'Username-only authentication cannot use a password.'
        ])

    def test_reports_invalid_boolean(self):
        error_msgs, _warn_msgs = validate_auth_config('''[MQTTSubscribe]
    send_username_without_password = maybe
''')
        self.assertEqual(error_msgs, [
            "Invalid 'send_username_without_password' option; expected a boolean."
        ])


class TestValidateTopicsSection(unittest.TestCase):
    def test_topic_configured_as_field(self):
        section = 'MQTTSubscribeDriver'
        topic_name = 'topic1'

        config_text = f'''
[topics]
    [[{topic_name}]]
        qos = 0
        name = foo
'''

        error_msgs, warn_msgs = validate_topic_section(config_text, section, topic_name, use_deprecated=True)

        self.assertEqual(warn_msgs, [])
        self.assertEqual(error_msgs, [])

    def test_topic_configured_as_field_with_deprecated_option(self):
        section = 'MQTTSubscribeDriver'
        topic_name = 'topic1'

        config_text = f'''
[topics]
    [[{topic_name}]]
        qos = 0
        name = foo
        use_topic_as_fieldname = True
'''

        error_msgs, warn_msgs = validate_topic_section(config_text, section, topic_name, use_deprecated=False)

        self.assertEqual(warn_msgs, ["'use_topic_as_fieldname' option is no longer needed and can be removed."])
        self.assertEqual(error_msgs, [])

    def test_subfield_with_deprecated_option(self):
        section = 'MQTTSubscribeDriver'
        topic_name = 'topic1'

        config_text = f'''
[topics]
    [[{topic_name}]]
        qos = 0
        [[[field1]]]
            [[[[subfields]]]]
                [[[[[subfield1]]]]]
                    label_map = foo
'''

        error_msgs, warn_msgs = validate_topic_section(config_text, section, topic_name, use_deprecated=False)

        self.assertEqual(warn_msgs, [])
        self.assertEqual(error_msgs, ["'label_map' is deprecated, use '[[topics]][[[topic name]]][[[[field name]]]]' name setting."])

    def test_subfield_with_current_option(self):
        section = 'MQTTSubscribeDriver'
        topic_name = 'topic1'

        config_text = f'''
[topics]
    [[{topic_name}]]
        qos = 0
        [[[field1]]]
            [[[[subfields]]]]
                [[[[[subfield1]]]]]
                    contains_total = True
'''

        error_msgs, warn_msgs = validate_topic_section(config_text, section, topic_name, use_deprecated=False)

        self.assertEqual(warn_msgs, [])
        self.assertEqual(error_msgs, [])

    def test_topic_has_field_options(self):
        section = 'MQTTSubscribeDriver'
        topic_name = 'topic1'

        config_text = f'''
[topics]
    [[{topic_name}]]
        qos = 0
        name = foo
        [[[field1]]]
'''

        error_msgs, warn_msgs = validate_topic_section(config_text, section, topic_name, use_deprecated=True)

        self.assertEqual(warn_msgs, [])
        self.assertEqual(error_msgs, [f"Unknown option, MQTTSubscribeDriver-topics-{topic_name}-name."])

    def test_topic_has_a_message_configuration(self):
        section = 'MQTTSubscribeDriver'
        topic_name = 'topic1'

        config_text = f'''
[topics]
    [[{topic_name}]]
        qos = 0
        name = foo
        [[[message]]]
'''

        error_msgs, warn_msgs = validate_topic_section(config_text, section, topic_name, use_deprecated=True)

        self.assertEqual(warn_msgs, [])
        self.assertEqual(error_msgs, [])

if __name__ == '__main__':
    helpers.run_tests()
