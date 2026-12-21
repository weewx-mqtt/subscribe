#
#    Copyright (c) 2026 Rich Bell <bellrichm@gmail.com>
#
#    See the file LICENSE.txt for your full rights.
#
""" Tests for the common paho mqtt code. """
import copy
import queue
import random
import ssl
import sys
import threading
import time
import types
import unittest

import configobj
import mock

import paho.mqtt.client as mqtt

import user.mqttcommon


def random_string():
    """ Return a string that is unique enough for test fixtures. """
    return f"string-{random.randint(100000, 999999)}"


# The default, TLS 1.2. A build without the legacy constant, as OpenSSL 4 is,
# reaches it through PROTOCOL_TLS_CLIENT, which means 'TLS 1.2 or newer'.
TLS_1_2 = getattr(ssl, 'PROTOCOL_TLSv1_2', ssl.PROTOCOL_TLS_CLIENT)


class TestSelectApi(unittest.TestCase):
    def test_v1_api_when_paho_v1(self):
        paho_v1 = mock.MagicMock(spec=['MQTTv31', 'MQTTv311', 'MQTTv5', 'Client'])

        with mock.patch('user.mqttcommon.mqtt', paho_v1):
            self.assertFalse(user.mqttcommon.has_v2_api())
            self.assertEqual(user.mqttcommon.select_api(mqtt.MQTTv311), user.mqttcommon.API_V1)

    def test_v2_mqtt3_api(self):
        paho_v2 = mock.MagicMock()

        with mock.patch('user.mqttcommon.mqtt', paho_v2):
            self.assertTrue(user.mqttcommon.has_v2_api())
            self.assertEqual(user.mqttcommon.select_api(mqtt.MQTTv31), user.mqttcommon.API_V2_MQTT3)
            self.assertEqual(user.mqttcommon.select_api(mqtt.MQTTv311), user.mqttcommon.API_V2_MQTT3)

    def test_v2_mqtt5_api(self):
        paho_v2 = mock.MagicMock()

        with mock.patch('user.mqttcommon.mqtt', paho_v2):
            self.assertEqual(user.mqttcommon.select_api(mqtt.MQTTv5), user.mqttcommon.API_V2_MQTT5)

    def test_unknown_protocol_selects_v2_mqtt5(self):
        paho_v2 = mock.MagicMock()

        with mock.patch('user.mqttcommon.mqtt', paho_v2):
            self.assertEqual(user.mqttcommon.select_api(0), user.mqttcommon.API_V2_MQTT5)


class TestParseProtocol(unittest.TestCase):
    def test_parse_protocol(self):
        self.assertEqual(user.mqttcommon.parse_protocol('MQTTv31'), mqtt.MQTTv31)
        self.assertEqual(user.mqttcommon.parse_protocol('MQTTv311'), mqtt.MQTTv311)
        self.assertEqual(user.mqttcommon.parse_protocol('MQTTv5'), mqtt.MQTTv5)

    def test_unknown_protocol_string(self):
        self.assertEqual(user.mqttcommon.parse_protocol('invalid'), 0)


class TestPahoLogMethods(unittest.TestCase):
    def test_maps_paho_levels_to_the_logger_methods(self):
        logger = mock.Mock()

        methods = user.mqttcommon.paho_log_methods(logger)

        self.assertIs(methods[mqtt.MQTT_LOG_INFO], logger.info)
        self.assertIs(methods[mqtt.MQTT_LOG_NOTICE], logger.info)
        self.assertIs(methods[mqtt.MQTT_LOG_WARNING], logger.info)
        self.assertIs(methods[mqtt.MQTT_LOG_ERR], logger.error)
        self.assertIs(methods[mqtt.MQTT_LOG_DEBUG], logger.debug)


class TestCreateClient(unittest.TestCase):
    @staticmethod
    def test_v1():
        paho_v1 = mock.MagicMock()

        with mock.patch('user.mqttcommon.mqtt', paho_v1):
            user.mqttcommon.create_client(user.mqttcommon.API_V1,
                                          client_id='id',
                                          protocol=mqtt.MQTTv311,
                                          userdata={},
                                          clean_session=True)

        paho_v1.Client.assert_called_once_with(protocol=mqtt.MQTTv311,
                                               client_id='id',
                                               userdata={},
                                               clean_session=True)

    @staticmethod
    def test_v1_defaults():
        paho_v1 = mock.MagicMock()

        with mock.patch('user.mqttcommon.mqtt', paho_v1):
            user.mqttcommon.create_client(user.mqttcommon.API_V1,
                                          client_id='id',
                                          protocol=mqtt.MQTTv31)

        paho_v1.Client.assert_called_once_with(protocol=mqtt.MQTTv31,
                                               client_id='id',
                                               userdata=None,
                                               clean_session=None)

    @staticmethod
    def test_v2_mqtt3():
        paho_v2 = mock.MagicMock()

        with mock.patch('user.mqttcommon.mqtt', paho_v2):
            user.mqttcommon.create_client(user.mqttcommon.API_V2_MQTT3,
                                          client_id='id',
                                          protocol=mqtt.MQTTv311,
                                          userdata={},
                                          clean_session=False)

        paho_v2.Client.assert_called_once_with(callback_api_version=paho_v2.CallbackAPIVersion.VERSION2,
                                               protocol=mqtt.MQTTv311,
                                               client_id='id',
                                               userdata={},
                                               clean_session=False)

    @staticmethod
    def test_v2_mqtt5_excludes_clean_session():
        paho_v2 = mock.MagicMock()
        paho_v2.MQTTv5 = mqtt.MQTTv5

        with mock.patch('user.mqttcommon.mqtt', paho_v2):
            user.mqttcommon.create_client(user.mqttcommon.API_V2_MQTT5,
                                          client_id='id',
                                          protocol=mqtt.MQTTv5,
                                          userdata={})

        paho_v2.Client.assert_called_once_with(callback_api_version=paho_v2.CallbackAPIVersion.VERSION2,
                                               protocol=mqtt.MQTTv5,
                                               client_id='id',
                                               userdata={})

    def test_invalid_api(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.create_client('invalid', client_id='id', protocol=mqtt.MQTTv311)

        self.assertEqual(error.exception.args[0], 'Invalid api, invalid.')


class TestConnect(unittest.TestCase):
    @staticmethod
    def test_v1():
        client = mock.Mock()

        user.mqttcommon.connect(client, user.mqttcommon.API_V1, host='host', port=1883, keepalive=60)

        client.connect.assert_called_once_with('host', 1883, 60)

    @staticmethod
    def test_v2_mqtt3():
        client = mock.Mock()

        user.mqttcommon.connect(client, user.mqttcommon.API_V2_MQTT3, host='host', port=1883, keepalive=60)

        client.connect.assert_called_once_with('host', 1883, 60)

    @staticmethod
    def test_v2_mqtt5():
        client = mock.Mock()

        user.mqttcommon.connect(client, user.mqttcommon.API_V2_MQTT5, host='host', port=1883,
                                keepalive=60, clean_start=True)

        client.connect.assert_called_once_with(host='host', port=1883, keepalive=60, clean_start=True)

    @staticmethod
    def test_v2_mqtt5_without_clean_start():
        client = mock.Mock()

        user.mqttcommon.connect(client, user.mqttcommon.API_V2_MQTT5, host='host', port=1883, keepalive=60)

        client.connect.assert_called_once_with(host='host', port=1883, keepalive=60, clean_start=None)

    def test_invalid_api(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.connect(mock.Mock(), 'invalid', host='host', port=1883, keepalive=60)

        self.assertEqual(error.exception.args[0], 'Invalid api, invalid.')


class TestConnectAsync(unittest.TestCase):
    @staticmethod
    def test_v1():
        client = mock.Mock()

        user.mqttcommon.connect_async(client, user.mqttcommon.API_V1, host='host', port=1883, keepalive=60)

        client.connect_async.assert_called_once_with('host', 1883, 60)

    @staticmethod
    def test_v2_mqtt3():
        client = mock.Mock()

        user.mqttcommon.connect_async(client, user.mqttcommon.API_V2_MQTT3,
                                      host='host', port=1883, keepalive=60)

        client.connect_async.assert_called_once_with('host', 1883, 60)

    @staticmethod
    def test_v2_mqtt5():
        client = mock.Mock()

        user.mqttcommon.connect_async(client, user.mqttcommon.API_V2_MQTT5, host='host', port=1883,
                                      keepalive=60, clean_start=True)

        client.connect_async.assert_called_once_with(host='host', port=1883, keepalive=60, clean_start=True)

    @staticmethod
    def test_v2_mqtt5_without_clean_start():
        client = mock.Mock()

        user.mqttcommon.connect_async(client, user.mqttcommon.API_V2_MQTT5,
                                      host='host', port=1883, keepalive=60)

        client.connect_async.assert_called_once_with(host='host', port=1883, keepalive=60, clean_start=None)

    def test_invalid_api(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.connect_async(mock.Mock(), 'invalid', host='host', port=1883, keepalive=60)

        self.assertEqual(error.exception.args[0], 'Invalid api, invalid.')


class TestConnectionValidation(unittest.TestCase):
    def test_empty_host(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.connect_async(mock.Mock(), user.mqttcommon.API_V1,
                                          host='', port=1883, keepalive=60)

        self.assertEqual(error.exception.args[0], 'Invalid host.')

    def test_invalid_port(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.connect_async(mock.Mock(), user.mqttcommon.API_V1,
                                          host='host', port=0, keepalive=60)

        self.assertEqual(error.exception.args[0], 'Invalid port number.')

    def test_negative_keepalive(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.connect_async(mock.Mock(), user.mqttcommon.API_V1,
                                          host='host', port=1883, keepalive=-1)

        self.assertEqual(error.exception.args[0], 'Keepalive must be >=0.')


class TestConfigureReconnectDelay(unittest.TestCase):
    @staticmethod
    def test_configure_reconnect_delay():
        client = mock.Mock()

        user.mqttcommon.configure_reconnect_delay(client, min_delay=1, max_delay=120)

        client.reconnect_delay_set.assert_called_once_with(min_delay=1, max_delay=120)


class TestPublishTracker(unittest.TestCase):
    @staticmethod
    def create_info(mid, published=False):
        info = mock.Mock()
        info.mid = mid
        info.is_published.return_value = published
        info.wait_for_publish.return_value = None
        return info

    def test_wait_for_oldest_is_a_no_op_when_empty(self):
        tracker = user.mqttcommon.PublishTracker()

        tracker.wait_for_oldest()

        self.assertFalse(tracker.inflight)

    def test_add_prunes_confirmed_publishes(self):
        tracker = user.mqttcommon.PublishTracker()

        tracker.add(self.create_info(1, published=True))
        tracker.add(self.create_info(2, published=False))

        self.assertEqual(list(tracker.inflight), [2])

    def test_add_drops_publishes_that_cannot_be_confirmed(self):
        tracker = user.mqttcommon.PublishTracker()

        tracker.add(self.create_info(1, published=False))
        failing = self.create_info(2)
        failing.is_published.side_effect = ValueError()
        tracker.inflight[2] = failing

        tracker.prune()

        self.assertEqual(len(tracker.inflight), 1)
        self.assertEqual(list(tracker.inflight), [1])

    def test_window_waits_for_the_oldest_unconfirmed_publish(self):
        tracker = user.mqttcommon.PublishTracker(max_outstanding=1)

        first = self.create_info(1, published=False)
        tracker.add(first)
        second = self.create_info(2, published=False)
        tracker.add(second)

        first.wait_for_publish.assert_called_once_with(None)
        self.assertEqual(list(tracker.inflight), [2])

    def test_window_wait_honours_the_timeout(self):
        tracker = user.mqttcommon.PublishTracker(max_outstanding=1)

        first = self.create_info(1, published=False)
        tracker.add(first, timeout=7)
        second = self.create_info(2, published=False)
        tracker.add(second, timeout=7)

        first.wait_for_publish.assert_called_once_with(7)
        self.assertEqual(list(tracker.inflight), [2])

    def test_unbounded_tracker_does_not_wait(self):
        tracker = user.mqttcommon.PublishTracker()

        first = self.create_info(1, published=False)
        tracker.add(first)
        tracker.add(self.create_info(2, published=False))

        first.wait_for_publish.assert_not_called()
        self.assertEqual(len(tracker.inflight), 2)


class TestDirectLogging(unittest.TestCase):
    def test_writes_directly_to_the_logger(self):
        with mock.patch('user.mqttcommon.logging') as mock_logging:
            name = random_string()
            text = random_string()

            user.mqttcommon.log_direct(name, 'INFO', text)

            entry = user.mqttcommon.Logger.create_entry(name, 'INFO', None, text)
            mock_logging.getLogger.assert_called_once_with('user.mqttcommon')
            mock_logging.getLogger.return_value.info.assert_called_once_with(
                user.mqttcommon.Logger.LOG_FORMAT, f"{entry['name']}-{entry['thread_id']}", text)


class TestWaitForInflight(unittest.TestCase):
    def test_waits_within_the_deadline_then_clears(self):
        tracker = user.mqttcommon.PublishTracker()
        first = mock.Mock()
        second = mock.Mock()
        tracker.inflight = {1: first, 2: second}

        with mock.patch('user.mqttcommon.time') as mock_time:
            mock_time.time.side_effect = [100, 100, 100]
            user.mqttcommon.wait_for_inflight(tracker, 2)

        first.wait_for_publish.assert_called_once_with(2)
        second.wait_for_publish.assert_called_once_with(2)
        self.assertFalse(tracker.inflight)

    def test_no_wait_without_a_timeout(self):
        tracker = user.mqttcommon.PublishTracker()
        info = mock.Mock()
        tracker.inflight = {1: info}

        user.mqttcommon.wait_for_inflight(tracker, 0)

        info.wait_for_publish.assert_not_called()
        self.assertEqual(len(tracker.inflight), 1)


class ReasonCodeStub:
    """ Mimics paho mqtt v2's ReasonCode, which is all the adapters rely on. """
    def __init__(self, value):
        self.value = value


class TestAdaptCallback(unittest.TestCase):
    @staticmethod
    def test_v1_on_connect():
        callback = mock.Mock()

        adapted = user.mqttcommon.adapt_callback(user.mqttcommon.API_V1, 'on_connect', callback)
        adapted('client', 'userdata', 'flags', 5)

        callback.assert_called_once_with('client', 'userdata', 'flags', 5, None)

    @staticmethod
    def test_v2_on_connect():
        callback = mock.Mock()

        adapted = user.mqttcommon.adapt_callback(user.mqttcommon.API_V2_MQTT5, 'on_connect', callback)
        adapted('client', 'userdata', 'flags', ReasonCodeStub(5), 'properties')

        callback.assert_called_once_with('client', 'userdata', 'flags', 5, 'properties')

    @staticmethod
    def test_v1_on_disconnect():
        callback = mock.Mock()

        adapted = user.mqttcommon.adapt_callback(user.mqttcommon.API_V1, 'on_disconnect', callback)
        adapted('client', 'userdata', 5)

        callback.assert_called_once_with('client', 'userdata', 5, None)

    @staticmethod
    def test_v2_on_disconnect_drops_disconnect_flags():
        callback = mock.Mock()

        adapted = user.mqttcommon.adapt_callback(user.mqttcommon.API_V2_MQTT3, 'on_disconnect', callback)
        adapted('client', 'userdata', 'disconnect_flags', ReasonCodeStub(5), 'properties')

        callback.assert_called_once_with('client', 'userdata', 5, 'properties')

    @staticmethod
    def test_v1_on_subscribe():
        callback = mock.Mock()

        adapted = user.mqttcommon.adapt_callback(user.mqttcommon.API_V1, 'on_subscribe', callback)
        adapted('client', 'userdata', 7, [0, 1])

        callback.assert_called_once_with('client', 'userdata', 7, [0, 1], None)

    @staticmethod
    def test_v2_on_subscribe():
        callback = mock.Mock()

        adapted = user.mqttcommon.adapt_callback(user.mqttcommon.API_V2_MQTT5, 'on_subscribe', callback)
        adapted('client', 'userdata', 7, [ReasonCodeStub(0), ReasonCodeStub(1)], 'properties')

        callback.assert_called_once_with('client', 'userdata', 7, [0, 1], 'properties')

    @staticmethod
    def test_v1_on_publish():
        callback = mock.Mock()

        adapted = user.mqttcommon.adapt_callback(user.mqttcommon.API_V1, 'on_publish', callback)
        adapted('client', 'userdata', 7)

        callback.assert_called_once_with('client', 'userdata', 7, None)

    @staticmethod
    def test_v2_on_publish_drops_reason_code():
        callback = mock.Mock()

        adapted = user.mqttcommon.adapt_callback(user.mqttcommon.API_V2_MQTT5, 'on_publish', callback)
        adapted('client', 'userdata', 7, ReasonCodeStub(0), 'properties')

        callback.assert_called_once_with('client', 'userdata', 7, 'properties')

    def test_invalid_event(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.adapt_callback(user.mqttcommon.API_V1, 'invalid', mock.Mock())

        self.assertEqual(error.exception.args[0], 'Invalid event, invalid.')

    def test_invalid_api(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.adapt_callback('invalid', 'on_connect', mock.Mock())

        self.assertEqual(error.exception.args[0], 'Invalid api, invalid.')


class TestReasonCodeString(unittest.TestCase):
    def test_v2_mqtt5_connect_reason_code(self):
        self.assertEqual(
            user.mqttcommon.reason_code_string(user.mqttcommon.API_V2_MQTT5, 'on_connect', 128),
            'Unspecified error.')

    def test_v2_mqtt5_connect_success(self):
        self.assertEqual(
            user.mqttcommon.reason_code_string(user.mqttcommon.API_V2_MQTT5, 'on_connect', 0),
            'Success.')

    def test_v2_mqtt5_disconnect_success(self):
        self.assertEqual(
            user.mqttcommon.reason_code_string(user.mqttcommon.API_V2_MQTT5, 'on_disconnect', 0),
            'Normal disconnection.')

    def test_v2_mqtt5_disconnect_failure(self):
        self.assertEqual(
            user.mqttcommon.reason_code_string(user.mqttcommon.API_V2_MQTT5, 'on_disconnect', 135),
            'Not authorized.')

    def test_v2_mqtt3_uses_the_converted_reason_code(self):
        self.assertEqual(
            user.mqttcommon.reason_code_string(user.mqttcommon.API_V2_MQTT3, 'on_connect', 136),
            'Server unavailable.')

    def test_v1_keeps_the_legacy_error_string(self):
        self.assertEqual(
            user.mqttcommon.reason_code_string(user.mqttcommon.API_V1, 'on_disconnect', 7),
            user.mqttcommon.mqtt.error_string(7))

    def test_accepts_a_reason_code_object(self):
        self.assertEqual(
            user.mqttcommon.reason_code_string(user.mqttcommon.API_V2_MQTT5, 'on_disconnect',
                                               mock.Mock(getName=mock.Mock(return_value='Unspecified error'))),
            'Unspecified error.')

    def test_unknown_v5_code_falls_back_to_error_string(self):
        self.assertEqual(
            user.mqttcommon.reason_code_string(user.mqttcommon.API_V2_MQTT5, 'on_connect', 5),
            user.mqttcommon.mqtt.error_string(5))

    def test_invalid_event(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.reason_code_string(user.mqttcommon.API_V1, 'invalid', 0)

        self.assertEqual(error.exception.args[0], 'Invalid event, invalid.')

    def test_invalid_api(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.reason_code_string('invalid', 'on_connect', 0)

        self.assertEqual(error.exception.args[0], 'Invalid api, invalid.')


class TestValidateUsernameOnly(unittest.TestCase):
    def test_accepts_none_password(self):
        self.assertIsNone(user.mqttcommon.validate_username_only('username', None))

    def test_accepts_empty_password(self):
        self.assertIsNone(user.mqttcommon.validate_username_only('username', ''))

    def test_rejects_missing_username(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.validate_username_only(None, None)

        self.assertNotIn('None', str(error.exception))

    def test_rejects_empty_username(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.validate_username_only('', None)

        self.assertNotIn('secret', str(error.exception))

    def test_rejects_non_string_username(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.validate_username_only(0, 'secret-password')

        self.assertNotIn('secret-password', str(error.exception))

    def test_rejects_nonempty_password_without_leaking_credentials(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.validate_username_only('secret-username', 'secret-password')

        self.assertNotIn('secret-username', str(error.exception))
        self.assertNotIn('secret-password', str(error.exception))

    def test_rejects_non_string_password(self):
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.validate_username_only('secret-username', 0)

        self.assertNotIn('secret-username', str(error.exception))


class TestApplyCredentials(unittest.TestCase):
    @staticmethod
    def test_credentials_set():
        client = mock.Mock()

        user.mqttcommon.apply_credentials(client, 'username', 'password')

        client.username_pw_set.assert_called_once_with('username', 'password')

    @staticmethod
    def test_username_only():
        client = mock.Mock()

        user.mqttcommon.apply_credentials(client, 'username', None)

        client.username_pw_set.assert_not_called()

    @staticmethod
    def test_password_only():
        client = mock.Mock()

        user.mqttcommon.apply_credentials(client, None, 'password')

        client.username_pw_set.assert_not_called()

    @staticmethod
    def test_no_credentials():
        client = mock.Mock()

        user.mqttcommon.apply_credentials(client, None, None)

        client.username_pw_set.assert_not_called()

    @staticmethod
    def test_explicit_false_preserves_pair_credentials():
        client = mock.Mock()

        user.mqttcommon.apply_credentials(client, 'username', 'password', username_only=False)

        client.username_pw_set.assert_called_once_with('username', 'password')

    @staticmethod
    def test_username_only_with_missing_password():
        client = mock.Mock()

        user.mqttcommon.apply_credentials(client, 'username', None, username_only=True)

        client.username_pw_set.assert_called_once_with('username', None)

    @staticmethod
    def test_username_only_with_empty_password():
        client = mock.Mock()

        user.mqttcommon.apply_credentials(client, 'username', '', username_only=True)

        client.username_pw_set.assert_called_once_with('username', None)

    def test_username_only_rejects_missing_username_without_calling_paho(self):
        client = mock.Mock()

        with self.assertRaises(ValueError):
            user.mqttcommon.apply_credentials(client, None, None, username_only=True)

        client.username_pw_set.assert_not_called()

    def test_username_only_rejects_password_without_leaking_credentials(self):
        client = mock.Mock()

        with self.assertRaises(ValueError) as error:
            user.mqttcommon.apply_credentials(client, 'secret-username', 'secret-password', username_only=True)

        self.assertNotIn('secret-username', str(error.exception))
        self.assertNotIn('secret-password', str(error.exception))
        client.username_pw_set.assert_not_called()

    def test_rejects_non_bool_mode(self):
        client = mock.Mock()

        with self.assertRaises(TypeError):
            user.mqttcommon.apply_credentials(client, 'username', 'password', username_only='false')

        client.username_pw_set.assert_not_called()


class TestConfigureTLS(unittest.TestCase):
    @staticmethod
    def format_error(option, value):
        return f"Invalid '{option}', {value}."

    @staticmethod
    def test_defaults():
        client = mock.Mock()

        user.mqttcommon.configure_tls(client, {}, format_error=TestConfigureTLS.format_error)

        client.tls_set.assert_called_once_with(ca_certs=None,
                                               certfile=None,
                                               keyfile=None,
                                               cert_reqs=ssl.CERT_REQUIRED,
                                               tls_version=TLS_1_2,
                                               ciphers=None)

    @staticmethod
    def test_configured_values():
        client = mock.Mock()
        tls_dict = {
            'certs_required': 'none',
            'tls_version': 'tls',
            'ca_certs': '/path/ca_certs',
            'certfile': '/path/certfile',
            'keyfile': '/path/keyfile',
            'ciphers': 'ciphers'
        }

        user.mqttcommon.configure_tls(client, tls_dict, format_error=TestConfigureTLS.format_error)

        client.tls_set.assert_called_once_with(ca_certs='/path/ca_certs',
                                               certfile='/path/certfile',
                                               keyfile='/path/keyfile',
                                               cert_reqs=ssl.CERT_NONE,
                                               tls_version=ssl.PROTOCOL_TLS,
                                               ciphers='ciphers')

    @staticmethod
    def test_empty_ca_certs_is_unset():
        client = mock.Mock()

        user.mqttcommon.configure_tls(client, {'ca_certs': ''}, format_error=TestConfigureTLS.format_error)

        client.tls_set.assert_called_once_with(ca_certs=None,
                                               certfile=None,
                                               keyfile=None,
                                               cert_reqs=ssl.CERT_REQUIRED,
                                               tls_version=TLS_1_2,
                                               ciphers=None)

    @staticmethod
    def test_none_options_are_unset():
        client = mock.Mock()

        user.mqttcommon.configure_tls(client, {'certfile': 'none', 'keyfile': 'None', 'ciphers': 'NONE'},
                                      format_error=TestConfigureTLS.format_error)

        client.tls_set.assert_called_once_with(ca_certs=None,
                                               certfile=None,
                                               keyfile=None,
                                               cert_reqs=ssl.CERT_REQUIRED,
                                               tls_version=TLS_1_2,
                                               ciphers=None)

    def test_invalid_certs_required(self):
        client = mock.Mock()

        with self.assertRaises(ValueError) as error:
            user.mqttcommon.configure_tls(client, {'certs_required': 'invalid'},
                                          format_error=TestConfigureTLS.format_error)

        self.assertEqual(error.exception.args[0], "Invalid 'certs_required', invalid.")

    def test_invalid_tls_version(self):
        client = mock.Mock()

        with self.assertRaises(ValueError) as error:
            user.mqttcommon.configure_tls(client, {'tls_version': 'invalid'},
                                          format_error=TestConfigureTLS.format_error)

        self.assertEqual(error.exception.args[0], "Invalid 'tls_version', invalid.")

    @staticmethod
    def ssl_without(*missing):
        """ The ssl module, as a build that does not provide the `missing` constants. """
        stub = types.SimpleNamespace(**{name: getattr(ssl, name) for name in dir(ssl)})
        for name in missing:
            if hasattr(stub, name):
                delattr(stub, name)
        return stub

    def test_tlsv12_falls_back_to_protocol_tls_client(self):
        # OpenSSL 4 no longer provides PROTOCOL_TLSv1_2, and CI runs OpenSSL 3,
        # so the build has to be stood in for.
        client = mock.Mock()

        with mock.patch('user.mqttcommon.ssl', self.ssl_without('PROTOCOL_TLSv1_2')):
            user.mqttcommon.configure_tls(client, {}, format_error=TestConfigureTLS.format_error)

        self.assertEqual(client.tls_set.call_args.kwargs['tls_version'], ssl.PROTOCOL_TLS_CLIENT)

    def test_missing_default_version_reports_the_default_name(self):
        client = mock.Mock()

        with mock.patch('user.mqttcommon.ssl',
                        self.ssl_without('PROTOCOL_TLSv1_2', 'PROTOCOL_TLS_CLIENT')):
            with self.assertRaises(ValueError) as error:
                user.mqttcommon.configure_tls(client, {}, format_error=TestConfigureTLS.format_error)

        self.assertEqual(error.exception.args[0], "Invalid 'tls_version', tlsv12.")
        client.tls_set.assert_not_called()

    def test_fallback_does_not_mask_a_missing_legacy_version(self):
        # Only the default is stood in for; an explicit legacy name stays unavailable.
        client = mock.Mock()

        with mock.patch('user.mqttcommon.ssl',
                        self.ssl_without('PROTOCOL_TLSv1', 'PROTOCOL_TLSv1_2')):
            with self.assertRaises(ValueError) as error:
                user.mqttcommon.configure_tls(client, {'tls_version': 'tlsv1'},
                                              format_error=TestConfigureTLS.format_error)

        self.assertEqual(error.exception.args[0], "Invalid 'tls_version', tlsv1.")


class TestPahoLogLevels(unittest.TestCase):
    def test_paho_log_levels(self):
        self.assertEqual(user.mqttcommon.PAHO_LOG_LEVELS[mqtt.MQTT_LOG_INFO], 'INFO')
        self.assertEqual(user.mqttcommon.PAHO_LOG_LEVELS[mqtt.MQTT_LOG_ERR], 'ERROR')
        self.assertEqual(user.mqttcommon.PAHO_LOG_LEVELS[mqtt.MQTT_LOG_DEBUG], 'DEBUG')


class TestApiLevel(unittest.TestCase):
    def test_api_level(self):
        # Bump deliberately when adding or changing shared surface, and raise the
        # consumers' required level in the same round.
        self.assertEqual(user.mqttcommon.MQTTCOMMON_API, (1, 5))


class TestLogger(unittest.TestCase):
    def test_log_messages_texts(self):
        # The thread entries' message texts are shared and looked up by id.
        self.assertEqual(user.mqttcommon.Logger.log_messages, {
            122002: "Logger thread is starting.",
            122003: "Logger thread is shut down.",
            124003: "Invalid log entry: {entry}.",
            124004: "Logger thread did not shut down within {timeout} seconds.",
        })

    def test_log_environment_logs_the_environment(self):
        with mock.patch('user.mqttcommon.logging') as mock_logging, \
                mock.patch.dict(sys.modules, {'weewx': mock.MagicMock(__version__='stub')}):
            mock_log = mock_logging.getLogger.return_value
            name = random_string()
            SUT = user.mqttcommon.Logger(name, log_queue=queue.Queue())
            # Drain the thread so the queued environment entries dispatch synchronously.
            SUT.shutdown(timeout=5)
            mock_log.reset_mock()

            SUT.log_environment({'StdArchive': {'record_augmentation': 'archive',
                                                'record_generation': 'generator'}}, '1.2.3-test')
            while not SUT.log_queue.empty():
                SUT.log_entry(SUT.log_queue.get_nowait())

            # The weewx/python/platform/locale/paho values are environment-specific; the rest is exact.
            self.assertEqual(mock_log.debug.call_count, 6)
            self.assertEqual(mock_log.info.call_count, 6)
            prefix = f"{name}-{threading.get_native_id()}"
            mock_log.info.assert_any_call("(%s) %s", prefix, "Version: 1.2.3-test.")
            mock_log.info.assert_any_call("(%s) %s", prefix, "Log level: 0.")
            mock_log.info.assert_any_call("(%s) %s", prefix, "Log debug: 0.")
            mock_log.info.assert_any_call("(%s) %s", prefix, "Log console: False.")
            mock_log.info.assert_any_call("(%s) %s", prefix, "Log file: None.")
            mock_log.debug.assert_any_call("(%s) %s", prefix, "Record augmentation: archive.")
            mock_log.debug.assert_any_call("(%s) %s", prefix, "Record generation: generator.")

    def test_init_starts_a_daemon_logger_thread(self):
        with mock.patch('user.mqttcommon.logging') as mock_logging:
            mock_log = mock_logging.getLogger.return_value
            log_queue = queue.Queue()
            name = random_string()

            SUT = user.mqttcommon.Logger(name, log_queue=log_queue)

            self.assertEqual(SUT.name, name)
            self.assertIs(SUT.log_queue, log_queue)
            self.assertTrue(SUT.log_thread.daemon)
            self.assertTrue(SUT.log_thread.is_alive())

            SUT.shutdown(timeout=5)

            self.assertFalse(SUT.log_thread.is_alive())
            # The thread logs its start and its exit, and nothing else.
            messages = [call[0][2] for call in mock_log.info.call_args_list]
            self.assertEqual(messages, ["Logger thread is starting.", "Logger thread is shut down."])

    def test_init_uses_the_supplied_logger_name(self):
        with mock.patch('user.mqttcommon.logging') as mock_logging:
            mock_log = mock_logging.getLogger.return_value
            SUT = user.mqttcommon.Logger(
                random_string(), log_queue=queue.Queue(), log_name='user.mqttcommon-supplied')

            mock_logging.getLogger.assert_called_with('user.mqttcommon-supplied')

            message = random_string()
            SUT.info(None, message)
            SUT.shutdown(timeout=5)

            # The start, the queued message, and the exit all log through the supplied logger.
            mock_log.info.assert_any_call("(%s) %s",
                                          f"{SUT.name}-{threading.get_native_id()}", message)
            self.assertEqual(mock_log.info.call_count, 3)

    def test_init_requires_a_name(self):
        with self.assertRaises(TypeError):
            user.mqttcommon.Logger()  # pylint: disable=no-value-for-parameter
        with self.assertRaises(TypeError):
            user.mqttcommon.Logger(config={'throttle': {}})  # pylint: disable=no-value-for-parameter

    def test_init_rejects_an_empty_name(self):
        with self.assertRaises(ValueError):
            user.mqttcommon.Logger('')

    def test_init_builds_a_log_queue_when_omitted(self):
        with mock.patch('user.mqttcommon.logging'):
            SUT = user.mqttcommon.Logger(random_string())

            self.assertIsInstance(SUT.log_queue, queue.Queue)
            SUT.shutdown(timeout=5)

    def test_init_config_applies_the_config_setup(self):
        name = random_string()
        with mock.patch('user.mqttcommon.logging') as mock_logging, \
                mock.patch.dict(sys.modules, {'weewx': mock.MagicMock(debug=0)}):
            mock_logging._checkLevel.return_value = 0
            config = {'throttle': {}}

            SUT = user.mqttcommon.Logger(name, config=config)

            self.assertEqual(SUT.name, name)
            self.assertIsNotNone(SUT.throttle)
            # weewx debugging off leaves the TRACE level set.
            self.assertEqual(SUT.trace_level, 5)
            SUT.shutdown(timeout=5)

            # The experimental throttle notice is queued, and logged after the thread's start entry.
            mock_logging.getLogger.return_value.info.assert_any_call(
                "(%s) %s", f"{name}-{threading.get_native_id()}",
                user.mqttcommon.MessageThrottle.NOTICE_EXPERIMENTAL)

    def test_setup_logging_adds_the_file_handler(self):
        with mock.patch('user.mqttcommon.logging') as mock_logging:
            SUT = user.mqttcommon.Logger(random_string(), log_queue=queue.Queue())
            SUT.shutdown(timeout=5)
            filename = random_string()

            SUT.filename = filename
            SUT._setup_logging()

            mock_logging.FileHandler.assert_called_once_with(filename, mode='w')
            SUT.log.addHandler.assert_called_once_with(mock_logging.FileHandler.return_value)

    def test_is_suppressed_drops_entries_without_a_log_type(self):
        SUT = user.mqttcommon.Logger(random_string(), log_queue=queue.Queue())
        SUT.shutdown(timeout=5)

        self.assertTrue(SUT.is_suppressed(user.mqttcommon.Logger.create_entry(random_string(), None, None, random_string())))
        self.assertFalse(SUT.is_suppressed(user.mqttcommon.Logger.create_entry(random_string(), 'INFO', None, random_string())))

    def test_is_suppressed_delegates_to_the_throttle(self):
        SUT = user.mqttcommon.Logger(random_string(), log_queue=queue.Queue())
        SUT.shutdown(timeout=5)

        throttle = mock.Mock()
        throttle.is_throttled.return_value = True
        SUT.throttle = throttle
        entry = user.mqttcommon.Logger.create_entry(random_string(), 'INFO', 1234, random_string())

        self.assertTrue(SUT.is_suppressed(entry))
        throttle.is_throttled.assert_called_once_with('INFO', 1234)

    def test_create_entry_captures_the_emitting_thread(self):
        name = random_string()
        text = random_string()

        entry = user.mqttcommon.Logger.create_entry(name, 'INFO', None, text)

        self.assertEqual(entry, {'name': name, 'log_type': 'INFO', 'msg_id': None, 'msg_text': text,
                                 'thread_id': threading.get_native_id(), 'archive_timestamp': None})

    def test_create_entry_carries_the_supplied_archive_timestamp(self):
        archive_timestamp = random.randint(1, 1000000)

        entry = user.mqttcommon.Logger.create_entry(random_string(), 'INFO', None, random_string(),
                                                    archive_timestamp)

        self.assertEqual(entry['archive_timestamp'], archive_timestamp)

    def test_queue_methods_create_the_expected_entries(self):
        with mock.patch('user.mqttcommon.logging'):
            name = random_string()
            texts = [random_string() for _ in range(4)]
            SUT = user.mqttcommon.Logger(name, log_queue=queue.Queue())
            # Drain the thread so the entries stay queued for assertion.
            SUT.shutdown(timeout=5)

            SUT.trace(1, texts[0])
            SUT.debug(2, texts[1])
            SUT.info(3, texts[2])
            SUT.error(4, texts[3])

        entries = []
        while not SUT.log_queue.empty():
            entries.append(SUT.log_queue.get_nowait())

        self.assertEqual([entry['name'] for entry in entries], [name] * 4)
        self.assertEqual([entry['log_type'] for entry in entries], ['TRACE', 'DEBUG', 'INFO', 'ERROR'])
        self.assertEqual([entry['msg_id'] for entry in entries], [1, 2, 3, 4])
        self.assertEqual([entry['msg_text'] for entry in entries], texts)
        self.assertEqual([entry['thread_id'] for entry in entries], [threading.get_native_id()] * 4)

    def test_log_methods_stamp_the_queueing_thread_id(self):
        with mock.patch('user.mqttcommon.logging') as mock_logging:
            mock_log = mock_logging.getLogger.return_value
            SUT = user.mqttcommon.Logger(random_string(), log_queue=queue.Queue())

            debug_message = random_string()
            info_message = random_string()
            error_message = random_string()
            thread_ids = []

            def log_messages():
                thread_ids.append(threading.get_native_id())
                SUT.debug(None, debug_message)
                SUT.info(None, info_message)
                SUT.error(None, error_message)

            thread = threading.Thread(target=log_messages)
            thread.start()
            thread.join()

            SUT.shutdown(timeout=5)

            # The message is logged with the id of the thread that queued it,
            # not the id of the logger thread, after the logger's name.
            prefix = f"{SUT.name}-{thread_ids[0]}"
            mock_log.debug.assert_called_once_with("(%s) %s", prefix, debug_message)
            mock_log.info.assert_any_call("(%s) %s", prefix, info_message)
            mock_log.error.assert_called_once_with("(%s) %s", prefix, error_message)

    def test_log_methods_render_the_default_format(self):
        with mock.patch('user.mqttcommon.logging') as mock_logging:
            mock_log = mock_logging.getLogger.return_value
            name = random_string()
            SUT = user.mqttcommon.Logger(name, log_queue=queue.Queue())

            no_record_message = random_string()
            SUT.info(None, no_record_message)

            SUT.archive_timestamp = random.randint(1, 1000000)
            record_message = random_string()
            SUT.info(None, record_message)

            SUT.shutdown(timeout=5)

            prefix = f"{name}-{threading.get_native_id()}"
            mock_log.info.assert_any_call("(%s) %s", prefix, no_record_message)
            mock_log.info.assert_any_call("(%s) %s", f"{prefix}-{SUT.archive_timestamp}", record_message)

    @staticmethod
    def _stopped_logger(name=None, log_queue=None):
        """ Construct a Logger and drain its thread, so log_entry calls are synchronous. """
        logger = user.mqttcommon.Logger(
            name or random_string(), log_queue=log_queue)
        logger.shutdown(timeout=5)
        return logger

    def test_log_entry_dispatches_the_log_types(self):
        with mock.patch('user.mqttcommon.logging') as mock_logging:
            mock_log = mock_logging.getLogger.return_value
            SUT = self._stopped_logger()
            mock_log.reset_mock()

            trace_name = random_string()
            trace_message = random_string()
            debug_name = random_string()
            debug_message = random_string()
            info_name = random_string()
            info_message = random_string()
            error_name = random_string()
            error_message = random_string()
            thread_id = threading.get_native_id()

            SUT.log_entry({'name': trace_name, 'log_type': 'TRACE', 'msg_text': trace_message,
                           'thread_id': thread_id, 'archive_timestamp': None})
            SUT.log_entry({'name': debug_name, 'log_type': 'DEBUG', 'msg_text': debug_message,
                           'thread_id': thread_id, 'archive_timestamp': None})
            SUT.log_entry({'name': info_name, 'log_type': 'INFO', 'msg_text': info_message,
                           'thread_id': thread_id, 'archive_timestamp': None})
            SUT.log_entry({'name': error_name, 'log_type': 'ERROR', 'msg_text': error_message,
                           'thread_id': thread_id, 'archive_timestamp': None})

            self.assertEqual(mock_log.debug.call_count, 2)
            mock_log.debug.assert_any_call("(%s) %s", f"{trace_name}-{thread_id}", trace_message)
            mock_log.debug.assert_any_call("(%s) %s", f"{debug_name}-{thread_id}", debug_message)
            mock_log.info.assert_called_once_with("(%s) %s", f"{info_name}-{thread_id}", info_message)
            mock_log.error.assert_called_once_with("(%s) %s", f"{error_name}-{thread_id}", error_message)

    def test_log_entry_uses_the_trace_level_when_set(self):
        with mock.patch('user.mqttcommon.logging') as mock_logging:
            mock_log = mock_logging.getLogger.return_value
            SUT = self._stopped_logger()
            SUT.trace_level = 5
            mock_log.reset_mock()

            trace_name = random_string()
            trace_message = random_string()
            thread_id = threading.get_native_id()

            SUT.log_entry({'name': trace_name, 'log_type': 'TRACE', 'msg_text': trace_message,
                           'thread_id': thread_id, 'archive_timestamp': None})

            mock_log.log.assert_called_once_with(5, "(%s) %s", f"{trace_name}-{thread_id}", trace_message)
            mock_log.debug.assert_not_called()

    def test_log_entry_with_no_log_type_is_skipped(self):
        with mock.patch('user.mqttcommon.logging') as mock_logging:
            mock_log = mock_logging.getLogger.return_value
            SUT = self._stopped_logger()
            mock_log.reset_mock()

            SUT.log_entry({'name': random_string(), 'log_type': None, 'msg_text': random_string()})

            mock_log.debug.assert_not_called()
            mock_log.info.assert_not_called()
            mock_log.error.assert_not_called()

    def test_log_entry_with_an_invalid_entry_raises(self):
        with mock.patch('user.mqttcommon.logging'):
            SUT = self._stopped_logger()

            with self.assertRaises(KeyError):  # unknown log type
                SUT.log_entry({'name': random_string(), 'log_type': random_string(),
                               'msg_text': random_string()})
            with self.assertRaises(KeyError):  # missing log type
                SUT.log_entry({})
            with self.assertRaises(TypeError):  # not a dict
                SUT.log_entry(random_string())


class TestShutdown(unittest.TestCase):
    def test_shutdown_drains_the_queue(self):
        with mock.patch('user.mqttcommon.logging') as mock_logging:
            mock_log = mock_logging.getLogger.return_value
            SUT = user.mqttcommon.Logger(random_string(), log_queue=queue.Queue())

            first = user.mqttcommon.Logger.create_entry(random_string(), 'INFO', None, random_string())
            second = user.mqttcommon.Logger.create_entry(random_string(), 'ERROR', None, random_string())
            SUT.log_queue.put(first)
            SUT.log_queue.put(second)

            SUT.shutdown(timeout=5)

            # The start message, the queued messages, and the exit message are logged in queue order.
            self.assertFalse(SUT.log_thread.is_alive())
            logged = [(call[0], call[1][2]) for call in mock_log.method_calls if call[0] in ('info', 'error')]
            self.assertEqual(logged, [('info', "Logger thread is starting."),
                                      ('info', first['msg_text']),
                                      ('error', second['msg_text']),
                                      ('info', "Logger thread is shut down.")])

    def test_shutdown_is_idempotent(self):
        with mock.patch('user.mqttcommon.logging') as mock_logging:
            mock_log = mock_logging.getLogger.return_value
            SUT = user.mqttcommon.Logger(random_string(), log_queue=queue.Queue())

            SUT.shutdown(timeout=5)
            leftover = {'name': random_string(), 'log_type': 'INFO', 'msg_text': random_string()}
            SUT.log_queue.put(leftover)

            SUT.shutdown(timeout=5)

            # The second shutdown neither joins again nor queues another sentinel.
            self.assertFalse(SUT.log_thread.is_alive())
            self.assertIs(SUT.log_queue.get_nowait(), leftover)
            with self.assertRaises(queue.Empty):
                SUT.log_queue.get_nowait()
            mock_log.error.assert_not_called()

    def test_shutdown_warns_when_the_logger_thread_does_not_shut_down(self):
        with mock.patch('user.mqttcommon.logging') as mock_logging:
            mock_log = mock_logging.getLogger.return_value
            name = random_string()
            SUT = user.mqttcommon.Logger(name, log_queue=queue.Queue())

            # Replace log_entry to simulate a stuck WeeWX log handler.
            block_entered = threading.Event()
            blocked = threading.Event()

            def block_entry(_entry):
                block_entered.set()
                blocked.wait(5)

            SUT.log_entry = block_entry

            SUT.log_queue.put({'name': random_string(), 'log_type': 'INFO',
                               'msg_text': random_string()})
            self.assertTrue(block_entered.wait(5))

            SUT.shutdown(timeout=0.05)

            expected_text = user.mqttcommon.Logger.log_messages[124004].format(timeout=0.05)
            mock_log.error.assert_called_once_with("(%s) %s",
                                                   f"{name}-{threading.get_native_id()}", expected_text)
            self.assertTrue(SUT.log_thread.is_alive())

            # Release the thread and wait for it to exit.
            blocked.set()
            SUT.log_thread.join(timeout=5)
            self.assertFalse(SUT.log_thread.is_alive())


class TestLoggerThread(unittest.TestCase):
    def test_run(self):
        mock_logger = mock.Mock()
        mock_logger.name = random_string()
        mock_logger.archive_timestamp = None
        mock_logger.create_entry.side_effect = user.mqttcommon.Logger.create_entry
        log_queue = queue.Queue()

        SUT = user.mqttcommon.LoggerThread(log_queue, mock_logger)

        debug_entry = {'name': random_string(), 'log_type': 'DEBUG', 'msg_text': random_string()}
        no_log_type_entry = {'name': random_string(), 'log_type': None, 'msg_text': random_string()}
        error_entry = {'name': random_string(), 'log_type': 'ERROR', 'msg_text': random_string()}

        log_queue.put(debug_entry)
        log_queue.put(no_log_type_entry)
        log_queue.put(error_entry)
        log_queue.put(None)

        SUT.start()
        SUT.join(timeout=5)

        self.assertFalse(SUT.is_alive())
        self.assertTrue(SUT.daemon)
        self.assertTrue(SUT.name.startswith('LoggerThread-'))

        entries = [call[0][0] for call in mock_logger.log_entry.call_args_list]
        self.assertEqual(len(entries), 5)
        self.assertEqual(entries[0], {'name': mock_logger.name, 'log_type': 'INFO', 'msg_id': 122002,
                                      'msg_text': "Logger thread is starting.", 'thread_id': SUT.native_id,
                                      'archive_timestamp': None})
        self.assertIs(entries[1], debug_entry)
        self.assertIs(entries[2], no_log_type_entry)
        self.assertIs(entries[3], error_entry)
        self.assertEqual(entries[4], {'name': mock_logger.name, 'log_type': 'INFO', 'msg_id': 122003,
                                      'msg_text': "Logger thread is shut down.",
                                      'thread_id': SUT.native_id, 'archive_timestamp': None})

    def test_run_invalid_entry(self):
        mock_logger = mock.Mock()
        mock_logger.name = random_string()
        mock_logger.archive_timestamp = None
        mock_logger.create_entry.side_effect = user.mqttcommon.Logger.create_entry
        log_queue = queue.Queue()

        invalid_entry = {'name': random_string(), 'log_type': random_string(),
                         'msg_text': random_string()}

        def log_entry(entry):
            if entry is invalid_entry:
                raise KeyError('log_type')

        mock_logger.log_entry.side_effect = log_entry

        SUT = user.mqttcommon.LoggerThread(log_queue, mock_logger)

        log_queue.put(invalid_entry)
        log_queue.put(None)

        SUT.start()
        SUT.join(timeout=5)

        self.assertFalse(SUT.is_alive())

        entries = [call[0][0] for call in mock_logger.log_entry.call_args_list]
        self.assertEqual(len(entries), 4)
        self.assertIs(entries[1], invalid_entry)
        # The invalid entry is replaced with a formatted error entry.
        self.assertEqual(entries[2], {'name': mock_logger.name, 'log_type': 'ERROR', 'msg_id': 124003,
                                      'msg_text': f"Invalid log entry: {invalid_entry}.",
                                      'thread_id': SUT.native_id, 'archive_timestamp': None})
        self.assertEqual(entries[3], {'name': mock_logger.name, 'log_type': 'INFO', 'msg_id': 122003,
                                      'msg_text': "Logger thread is shut down.",
                                      'thread_id': SUT.native_id, 'archive_timestamp': None})


class TestMessageThrottle(unittest.TestCase):
    @staticmethod
    def _throttle_config(max_count=None, duration=None):
        return {'max': max_count, 'duration': duration}

    def test_none_key_is_not_throttled(self):
        throttle_config = {
            'category': {'ERROR': self._throttle_config(random.randint(1, 10), random.randint(1, 10))},
            'message': {},
        }
        SUT = user.mqttcommon.MessageThrottle(throttle_config)

        with mock.patch.object(user.mqttcommon.MessageThrottle, '_check_message') as mock_check_message:
            self.assertFalse(SUT.is_throttled('ERROR', None))

            mock_check_message.assert_not_called()

    def test_no_config_is_not_throttled(self):
        SUT = user.mqttcommon.MessageThrottle()

        self.assertFalse(SUT.is_throttled('ERROR', random.randint(1000, 9999)))
        self.assertEqual(SUT.logged_ids, {})

    def test_message_tier_is_used(self):
        logging_level = 'ERROR'
        msg_id = random.randint(1000, 9999)
        message_config = self._throttle_config(random.randint(1, 10), random.randint(1, 10))
        throttle_config = {
            'category': {
                'ALL': self._throttle_config(random.randint(1, 10), random.randint(1, 10)),
                logging_level: self._throttle_config(random.randint(1, 10), random.randint(1, 10)),
            },
            'message': {msg_id: message_config},
        }
        SUT = user.mqttcommon.MessageThrottle(throttle_config)

        with mock.patch.object(user.mqttcommon.MessageThrottle, '_check_message') as mock_check_message:
            SUT.is_throttled(logging_level, msg_id)

            mock_check_message.assert_called_once_with(msg_id, message_config)

    def test_category_tier_is_used(self):
        logging_level = 'ERROR'
        msg_id = random.randint(1000, 9999)
        category_config = self._throttle_config(random.randint(1, 10), random.randint(1, 10))
        throttle_config = {
            'category': {
                'ALL': self._throttle_config(random.randint(1, 10), random.randint(1, 10)),
                logging_level: category_config,
            },
            'message': {},
        }
        SUT = user.mqttcommon.MessageThrottle(throttle_config)

        with mock.patch.object(user.mqttcommon.MessageThrottle, '_check_message') as mock_check_message:
            SUT.is_throttled(logging_level, msg_id)

            mock_check_message.assert_called_once_with(msg_id, category_config)

    def test_all_tier_is_used(self):
        msg_id = random.randint(1000, 9999)
        all_config = self._throttle_config(random.randint(1, 10), random.randint(1, 10))
        throttle_config = {
            'category': {'ALL': all_config},
            'message': {},
        }
        SUT = user.mqttcommon.MessageThrottle(throttle_config)

        with mock.patch.object(user.mqttcommon.MessageThrottle, '_check_message') as mock_check_message:
            SUT.is_throttled('INFO', msg_id)

            mock_check_message.assert_called_once_with(msg_id, all_config)

    def test_no_tier_is_used(self):
        throttle_config = {
            'category': {'ERROR': self._throttle_config(random.randint(1, 10), random.randint(1, 10))},
            'message': {},
        }
        SUT = user.mqttcommon.MessageThrottle(throttle_config)

        with mock.patch.object(user.mqttcommon.MessageThrottle, '_check_message') as mock_check_message:
            self.assertFalse(SUT.is_throttled('INFO', random.randint(1000, 9999)))

            mock_check_message.assert_not_called()

    def test_max_is_none(self):
        msg_id = random.randint(1000, 9999)
        throttle_config = self._throttle_config(None, random.randint(60, 600))
        SUT = user.mqttcommon.MessageThrottle()

        with mock.patch('user.mqttcommon.time') as mock_time:
            self.assertFalse(SUT._check_message(msg_id, throttle_config))

            self.assertEqual(SUT.logged_ids, {})
            self.assertEqual(mock_time.time.call_count, 0)

    def test_duration_zero_first_message_is_throttled(self):
        msg_id = random.randint(1000, 9999)
        throttle_config = self._throttle_config(random.randint(1, 1000), 0)
        SUT = user.mqttcommon.MessageThrottle()

        with mock.patch('user.mqttcommon.time') as mock_time:
            self.assertTrue(SUT._check_message(msg_id, throttle_config))

            self.assertEqual(SUT.logged_ids, {msg_id: {'count': 1}})
            self.assertEqual(mock_time.time.call_count, 0)

    def test_duration_zero_within_count_is_throttled(self):
        msg_id = random.randint(1000, 9999)
        count = random.randint(1, 10)
        throttle_config = self._throttle_config(random.randint(count, 1000), 0)
        SUT = user.mqttcommon.MessageThrottle()

        with mock.patch('user.mqttcommon.time') as mock_time:
            SUT.logged_ids = {msg_id: {'count': count}}

            self.assertTrue(SUT._check_message(msg_id, throttle_config))

            self.assertEqual(SUT.logged_ids, {msg_id: {'count': count + 1}})
            self.assertEqual(mock_time.time.call_count, 0)

    def test_duration_zero_summary_is_emitted(self):
        msg_id = random.randint(1000, 9999)
        max_count = random.randint(1, 100)
        count = max_count * random.randint(2, 9)
        summaries = []
        throttle_config = self._throttle_config(max_count, 0)
        SUT = user.mqttcommon.MessageThrottle(log_summary=summaries.append)

        with mock.patch('user.mqttcommon.time') as mock_time:
            SUT.logged_ids = {msg_id: {'count': count}}

            self.assertFalse(SUT._check_message(msg_id, throttle_config))

            self.assertEqual(SUT.logged_ids, {msg_id: {'count': count + 1}})
            self.assertEqual(summaries, [f"{count + 1} of {max_count} messages have been suppressed."])
            self.assertEqual(mock_time.time.call_count, 0)

    def test_window_first_message_is_logged(self):
        msg_id = random.randint(1000, 9999)
        duration = random.randint(60, 600)
        throttle_config = self._throttle_config(random.randint(1, 1000), duration)
        now = int(time.time())
        SUT = user.mqttcommon.MessageThrottle()

        with mock.patch('user.mqttcommon.time') as mock_time:
            mock_time.time.return_value = now

            self.assertFalse(SUT._check_message(msg_id, throttle_config))

            self.assertEqual(SUT.logged_ids, {msg_id: {'window': int(now // duration), 'count': 1}})

    def test_window_change_resets_count(self):
        msg_id = random.randint(1000, 9999)
        duration = random.randint(60, 600)
        count = random.randint(1, 100)
        now = time.time()
        throttle_config = self._throttle_config(random.randint(1, 1000), duration)
        SUT = user.mqttcommon.MessageThrottle()

        with mock.patch('user.mqttcommon.time') as mock_time:
            mock_time.time.return_value = now

            SUT.logged_ids = {msg_id: {'window': -1, 'count': count}}

            self.assertFalse(SUT._check_message(msg_id, throttle_config))

            self.assertEqual(SUT.logged_ids, {msg_id: {'window': int(now // duration), 'count': 1}})

    def test_message_within_threshold(self):
        msg_id = random.randint(1000, 9999)
        duration = random.randint(60, 600)
        count = random.randint(1, 100)
        now = time.time()
        window = int(now // duration)
        throttle_config = self._throttle_config(count + 1, duration)
        SUT = user.mqttcommon.MessageThrottle()

        with mock.patch('user.mqttcommon.time') as mock_time:
            mock_time.time.return_value = now

            SUT.logged_ids = {msg_id: {'window': window, 'count': count}}

            self.assertFalse(SUT._check_message(msg_id, throttle_config))

            self.assertEqual(SUT.logged_ids, {msg_id: {'window': window, 'count': count + 1}})

    def test_window_summary_is_emitted(self):
        msg_id = random.randint(1000, 9999)
        duration = random.randint(60, 600)
        max_count = random.randint(1, 100)
        count = max_count * random.randint(2, 9) - 1
        threshold = count + 1
        now = duration
        window = int(now // duration)
        summaries = []
        throttle_config = self._throttle_config(max_count, duration)
        SUT = user.mqttcommon.MessageThrottle(log_summary=summaries.append)

        with mock.patch('user.mqttcommon.time') as mock_time:
            mock_time.time.return_value = now

            SUT.logged_ids = {msg_id: {'window': window, 'count': count}}

            self.assertFalse(SUT._check_message(msg_id, throttle_config))

            self.assertEqual(SUT.logged_ids, {msg_id: {'window': window, 'count': threshold}})
            self.assertEqual(summaries, [f"{threshold - max_count} messages have been suppressed in window id: {window}."])

    def test_message_is_over_threshold(self):
        msg_id = random.randint(1000, 9999)
        duration = random.randint(60, 600)
        count = random.randint(10, 100)
        now = duration
        window = int(now // duration)
        throttle_config = self._throttle_config(count - 3, duration)
        SUT = user.mqttcommon.MessageThrottle()

        with mock.patch('user.mqttcommon.time') as mock_time:
            mock_time.time.return_value = now

            SUT.logged_ids = {msg_id: {'window': window, 'count': count}}

            self.assertTrue(SUT._check_message(msg_id, throttle_config))

            self.assertEqual(SUT.logged_ids, {msg_id: {'window': window, 'count': count + 1}})

    def test_summary_without_callback_is_dropped(self):
        msg_id = random.randint(1000, 9999)
        duration = random.randint(60, 600)
        max_count = random.randint(1, 100)
        count = max_count * random.randint(2, 9) - 1
        now = duration
        window = int(now // duration)
        throttle_config = self._throttle_config(max_count, duration)
        SUT = user.mqttcommon.MessageThrottle()

        with mock.patch('user.mqttcommon.time') as mock_time:
            mock_time.time.return_value = now

            SUT.logged_ids = {msg_id: {'window': window, 'count': count}}

            self.assertFalse(SUT._check_message(msg_id, throttle_config))

            self.assertEqual(SUT.logged_ids, {msg_id: {'window': window, 'count': count + 1}})


class TestMessageThrottleParseConfig(unittest.TestCase):
    def test_throttle_not_in_config(self):
        config = configobj.ConfigObj({})

        expected_throttle_config = {
            'category': {},
            'message': {},
        }

        self.assertDictEqual(user.mqttcommon.MessageThrottle.parse_config(config), expected_throttle_config)

    def test_empty_throttle_section(self):
        config_dict = {
            'throttle': {}
        }
        config = configobj.ConfigObj(config_dict)

        expected_throttle_config = {
            'category': {},
            'message': {},
        }

        self.assertDictEqual(user.mqttcommon.MessageThrottle.parse_config(config), expected_throttle_config)

    def test_throttle_category_section(self):
        category = {
            'ERROR': {
                'max': random.randint(1, 10),
                'duration': random.randint(1, 10),
            }
        }

        config_dict = {
            'throttle': {
                'category': copy.deepcopy(category),
            }
        }
        config = configobj.ConfigObj(config_dict)

        expected_throttle_config = {
            'category': copy.deepcopy(category),
            'message': {},
        }

        self.assertDictEqual(user.mqttcommon.MessageThrottle.parse_config(config), expected_throttle_config)

    def test_parse_config_does_not_mutate_the_input(self):
        config_dict = {
            'throttle': {
                'category': {
                    'ERROR': {
                        'max': '10',
                        'duration': '60',
                    }
                }
            }
        }
        config = configobj.ConfigObj(config_dict)

        parsed = user.mqttcommon.MessageThrottle.parse_config(config)

        self.assertEqual(config['throttle']['category']['ERROR']['max'], '10')
        self.assertEqual(config['throttle']['category']['ERROR']['duration'], '60')
        self.assertEqual(parsed['category']['ERROR']['max'], 10)
        self.assertEqual(parsed['category']['ERROR']['duration'], 60)

    def test_invalid_category_specified(self):
        category_name = f"NOT_A_CATEGORY-{random.randint(1000, 9999)}"
        category = {
            category_name: {}
        }

        config_dict = {
            'throttle': {
                'category': copy.deepcopy(category),
            }
        }
        config = configobj.ConfigObj(config_dict)
        with self.assertRaises(ValueError) as error:
            user.mqttcommon.MessageThrottle.parse_config(config)

        self.assertEqual(error.exception.args[0],
                         f"Invalid category, {category_name}. "
                         "Valid categories are ['ALL', 'ERROR', 'INFO', 'DEBUG', 'TRACE'].")

    def test_category_missing_max(self):
        category_name = 'ERROR'
        category = {
            category_name: {
                'duration': random.randint(1, 10),
            }
        }

        config_dict = {
            'throttle': {
                'category': copy.deepcopy(category),
            }
        }
        config = configobj.ConfigObj(config_dict)

        with self.assertRaises(ValueError) as error:
            user.mqttcommon.MessageThrottle.parse_config(config)
        self.assertEqual(error.exception.args[0], f"{category_name} is missing 'max' configuration option.")

    def test_category_missing_duration(self):
        category_name = 'ERROR'
        category = {
            category_name: {
                'max': random.randint(1, 10),
            }
        }

        config_dict = {
            'throttle': {
                'category': copy.deepcopy(category),
            }
        }
        config = configobj.ConfigObj(config_dict)

        with self.assertRaises(ValueError) as error:
            user.mqttcommon.MessageThrottle.parse_config(config)
        self.assertEqual(error.exception.args[0], f"{category_name} is missing 'duration' configuration option.")

    def test_messages_missing_max(self):
        message_id = f"message-{random.randint(1000, 9999)}"
        message = {
            message_id: {
                'duration': random.randint(1, 10),
            }
        }

        config_dict = {
            'throttle': {
                'messages': copy.deepcopy(message),
            }
        }
        config = configobj.ConfigObj(config_dict)

        with self.assertRaises(ValueError) as error:
            user.mqttcommon.MessageThrottle.parse_config(config)
        self.assertEqual(error.exception.args[0], f"{message_id} is missing 'max' configuration option.")

    def test_messages_missing_duration(self):
        message_id = f"message-{random.randint(1000, 9999)}"
        message = {
            message_id: {
                'max': random.randint(1, 10),
            }
        }

        config_dict = {
            'throttle': {
                'messages': copy.deepcopy(message),
            }
        }
        config = configobj.ConfigObj(config_dict)

        with self.assertRaises(ValueError) as error:
            user.mqttcommon.MessageThrottle.parse_config(config)
        self.assertEqual(error.exception.args[0], f"{message_id} is missing 'duration' configuration option.")

    def test_no_messages_specified_in_message_section(self):
        msg_id_int = random.randint(1000, 9999)
        message_id = str(msg_id_int)
        message = {
            message_id: {
                'duration': random.randint(1, 10),
                'max': random.randint(1, 10),
            }
        }

        config_dict = {
            'throttle': {
                'messages': copy.deepcopy(message),
            }
        }
        config = configobj.ConfigObj(config_dict)

        expected_throttle_config = {
            'category': {},
            'message': {
                msg_id_int: copy.deepcopy(message[message_id])
            },
        }

        self.assertDictEqual(user.mqttcommon.MessageThrottle.parse_config(config), expected_throttle_config)

    def test_single_message_specified_in_message_section(self):
        messages_name = f"messages-{random.randint(1000, 9999)}"
        msg_id_int = random.randint(1000, 9999)
        message_ids = str(msg_id_int)
        message = {
            messages_name: {
                'duration': random.randint(1, 10),
                'max': random.randint(1, 10),
                'messages': message_ids,
            }
        }

        config_dict = {
            'throttle': {
                'messages': copy.deepcopy(message),
            }
        }
        config = configobj.ConfigObj(config_dict)

        expected_throttle_config = {
            'category': {},
            'message': {
                msg_id_int: copy.deepcopy(message[messages_name])
            },
        }
        del expected_throttle_config['message'][msg_id_int]['messages']

        self.assertDictEqual(user.mqttcommon.MessageThrottle.parse_config(config), expected_throttle_config)

    def test_multiple_messages_specified_in_message_section(self):
        messages_name = f"messages-{random.randint(1000, 9999)}"
        message_ids = [str(random.randint(1000, 9999)), str(random.randint(1000, 9999))]
        duration = random.randint(1, 10)
        max_count = random.randint(1, 10)
        message = {
            messages_name: {
                'duration': duration,
                'max': max_count,
                'messages': message_ids,
            }
        }

        config_dict = {
            'throttle': {
                'messages': copy.deepcopy(message),
            }
        }
        config = configobj.ConfigObj(config_dict)

        expected_throttle_config = {
            'category': {},
            'message': {
            },
        }
        for message_id in message_ids:
            expected_throttle_config['message'][int(message_id)] = {
                'duration': duration,
                'max': max_count,
            }

        self.assertDictEqual(user.mqttcommon.MessageThrottle.parse_config(config), expected_throttle_config)

    def test_message_id_in_list_already_specified(self):
        messages_name = f"messages-{random.randint(1000, 9999)}"
        msg_id_int = random.randint(1000, 9999)
        message_ids = str(msg_id_int)
        message = {
            message_ids: {
                'duration': random.randint(1, 10),
                'max': random.randint(1, 10),
            },
            messages_name: {
                'duration': random.randint(1, 10),
                'max': random.randint(1, 10),
                'messages': message_ids,
            },
        }

        config_dict = {
            'throttle': {
                'messages': copy.deepcopy(message),
            }
        }
        config = configobj.ConfigObj(config_dict)

        with self.assertRaises(ValueError) as error:
            user.mqttcommon.MessageThrottle.parse_config(config)

        self.assertEqual(error.exception.args[0], f"Message id {message_ids} has been configured multiple times.")

    def test_message_id_already_specified(self):
        messages_name = f"messages-{random.randint(1000, 9999)}"
        msg_id_int = random.randint(1000, 9999)
        message_ids = str(msg_id_int)
        message = {
            messages_name: {
                'duration': random.randint(1, 10),
                'max': random.randint(1, 10),
                'messages': message_ids,
            },
            message_ids: {
                'duration': random.randint(1, 10),
                'max': random.randint(1, 10),
            },
        }

        config_dict = {
            'throttle': {
                'messages': copy.deepcopy(message),
            }
        }
        config = configobj.ConfigObj(config_dict)

        with self.assertRaises(ValueError) as error:
            user.mqttcommon.MessageThrottle.parse_config(config)

        self.assertEqual(error.exception.args[0], f"Message id {message_ids} has been configured multiple times.")


if __name__ == '__main__':
    unittest.main()
