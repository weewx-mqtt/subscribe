# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

- B5 (optional, separate): `apply_value_type_validation(section, typed_checks, *, error_msgs, ...)`,
  an additional `configobj.validate.Validator`-based value-type layer on top of structural checks;
  it now lives in `mqttsubscribe.py` alongside the structural core it extends;
  layer-1 unchanged; `REPLACE_ME`/`NOT_SET` skipped; not wired into `_check_deprecated_options`.

- `REPLACE_ME` policy clarified: in user config it means 'must be replaced' (scalar ->
  `A value is required for ...`; `REPLACE_ME` subsection -> `A value is required for ...REPLACE_ME.`);
  in `CONFIG_SPEC_TEXT` it marks an arbitrary-name template section/key. `REPLACE_ME_TOO`
  (second `[[topics]]` example) and `NOT_SET` are documentation defaults, not checked sentinels;
  `name = REPLACE_ME`/`type = REPLACE_ME` are `CONFIG_SPEC_TEXT` defaults and don't trip checks on real config.

- `[[weewx]]` is no longer reported as an unknown option; it is validated semantically by
  `ManageWeewxConfig` (`119001-119003`: missing `group`, missing `unit_system`, invalid unit
  system). Structural checking is carved out via `ConfigValidator.carve_out_sections`.

- `stop_on_validation_errors` default is now explicitly `false` everywhere: `CONFIG_SPEC_TEXT`,
  `install.py`, generated `mqttsubscribe.example.conf`, runtime fallback, docs. Previously the
  shipped value and `CONFIG_SPEC_TEXT` were `true` while the runtime default was `false`.

- Internal: configuration validation (`MQTTSubscribeConfiguration`) now wraps a reusable
  `ConfigValidator` (`bin/user/weewx_common.py`); the `stop_on_validation_errors` policy is
  factored into `apply_stop_on_validation_errors`. No user-facing behavior change.

- Direct logging now comes from the shared `user.mqttcommon` (API 1.3).
- Documented how `clean_session`, `clean_start` and `clientid` affect QoS 1 and 2 messages
  across a restart.
- Internal: resolved topic configuration is read directly by the remaining call sites,
  the service and driver share their shutdown tail, and test setup is shared across the suites.

## [3.4.0]

### Enhancements

- Open SSL 4 and python dropped tls 1.2 constant. MQTTSubscribe now handles this gracefully.

### Fixed

- Removed MQTTSubscribe.py
  It was conflicting with mqttsubscribe.py on OS's that do not support mixed cased file names.
- Internal
  Build improvements

## [3.3.2]

### Internal

- Bump version of MQTTCommon. No impact to end user.

## [3.3.1]

- Forgot to bump version when releasing 3.3.0

## [3.3.0]

### Enhancements

- Add the 'wait_for_thread_shutdown' option to control how long shutdown waits for
  the logger thread. The network loop is now stopped before the logger thread.
- Added the 'log_mqtt' option, it replaces the 'log' option.
  'log' is deprecated, remains supported, and is scheduled to be removed in V4.
- Fail loudly at import when an older 'user.mqttcommon' copy is loaded (an
  install-order overwrite by another weewx-mqtt extension).
 - Converge on a common logging format across all of the weewx-mqtt extensions.
 - Shutdown now logs a start line and a completion line, and shutdown lines are no
  longer attributed to the last archive record.
 - Startup environment lines use the shared 'Label: value.' format, and are logged only
  when the component is enabled.
 - Connection lifecycle messages use the shared wording ('Connecting to host:port.',
  'Connected with result code ..., ...', 'Connection flags: ...', 'Subscribing to topic,
  mid ..., result code ...', 'Subscription acknowledged, mid ..., result code ...').
 - Error and validation messages use the shared wording ('Unable to ...: ...',
  'Invalid <thing>, <value>.', and one trailing period).
 - Deprecation messages use the shared wording ('<option> is deprecated, use <replacement>.'),
  with one trailing period. This includes the 'MQTTSubscribe.py' shim.
 - Log messages use consistent terminology and spelling ('qos', 'clean_start').
 - Trace and debug messages use the shared wording ('Label: value.' and one trailing period).
 - Configuration diagnostics use the 'Label: value.' format ('Configuration (password removed): ...',
  'Client id: ...', 'Clean start: ...', 'Protocol: ...', 'Binding: ...'), and protocol and
  clean-start are logged by name instead of their numeric paho values.
 - Command line output uses the shared wording. Help, prompts and errors have consistent
  spelling and punctuation, and '--version' prints '<program> <version>'.

### Fixed

- Detect deprecated options when a topic is configured as a field and in subfields.
- Use the '[MQTTSubscribe]' section as a fallback when '[MQTTSubscribeDriver]' is missing.
- Use the MQTT field name when 'expires_after' is configured without 'name'.
- Report the correct error when an array has more values than its configured subfields.
- Report the number of queued items, not the queue dictionary size, in the 'leaving queue' trace.
- Convert 'max_queue' to an integer and apply the limit to the data queue.
- Honor a custom 'flatten_delimiter' when flattening nested JSON and arrays.
- Convert 'conversion_error_to_none' to a boolean at the topic and field level.
- Log the configured datetime format in the datetime conversion trace.
- Keep cumulative totals separate for each topic so same-named fields do not share state.
- Fix parse mode when '--top-level' is not specified.

### Internal

- Log messages are now queued and written by a dedicated logger thread.
  This makes logging thread safe and the throttled message state deterministic.

## [3.2.0]

### Enhancements

- Rename MQTTSubscribe.py to mqttsubscribe.py (improved maintainability).
- Name the threads that are created.
- Move wiki to github pages.
- Named the created threads (easier to debug).

### Fixed

- Interactive reconfigure of MQTTSubscribeDriver (#13).
- MQTT logging.

### Build Improvements

- Remove old build code.
- Add codacy to pipeline.

## [3.1.0]

### Enhancements

- Caching now supported when binding to loop packets and generation of archive records is set to hardware (#178).
- Ability to throttle log messages (#179)
  This is experimental and therefore has limited support and could be removed in the future.

### Fixed

- Subfields now inherit the 'ignore' setting (#219)

### Build Improvements

- Build migrated from Appveyor to Github.
- More and improved tests.

python 3.9 or higher is now required.
- Earlier versions might work, but are no longer tested and therefore not officially supported.

## [3.0.0]

**IMPORTANT**
- python 3.7 or higher is now required.
- WeeWX 4.6.1 or higher is now required.
- On startup, the MQTTSubscribe configuration is validated.
  By default, configuration errors will be logged. (Note, in prior versions some of these were silently ignored.)
  To 'fail' when there is an error and not start WeeWX, set 'stop_on_validation_errors = true'.
- For more information see, https://github.com/bellrichm/WeeWX-MQTTSubscribe/wiki/Upgrade-Guide#upgrading-to-v3-from-v2

### Enhancements

- Configuration mode
  Provide functions to export, update, and validate MQTTSubscribe's configuration.
  For more information see, https://github.com/bellrichm/WeeWX-MQTTSubscribe/wiki/Configurator-Mode.
- Simulation mode
  Simulates running MQTTSubscribe as a WeeWX driver or service.
  For more information see, https://github.com/bellrichm/WeeWX-MQTTSubscribe/wiki/Simulator-mode
- Parser mode
  Read a MQTT 'message' from a file, parse it and extract the data.
  For more information see, https://github.com/bellrichm/WeeWX-MQTTSubscribe/wiki/Parser-mode
- MQTTSubscribe's configuration is now validated on startup.
- Support for MQTT v5.
- Support for paho-mqtt v2.
- Version of paho-mqtt is now logged.

## [2.3.0]

### Fixed

- Cache (expires_after) is valid when bound to the archive record.

### Enhancements

- On a connection error, display text reason along with numerical return code.
- Support more complex json messages.
  For an example see, https://github.com/bellrichm/WeeWX-MQTTSubscribe/wiki/json-example#complex-json

## [2.2.3]

### Fixed

- Failing when binding is archive and caching is configured because RecordCache was not instantiated.
- Fail when record generation is hardware, binding is loop, and caching is configured.
  As of now this configuration is not supported.

### Enhancements

- Align instructions to a package install. Package installs set the path.
  The use of $BIN_ROOT was misleading/wrong.
- Additional/improved logging.

### Internal

- Revamped management of multiple python versions in local development enviroment.
- Issues waiting for information from submitter are automatcally marked stale and closed.
- Ability to configure python versions to not test with.
  Useful if Appveyor images are broken.
- Update Appveyor build to work with WeeWX v5.

## [2.2.2]

### Fixed

- When a subset of subfields is ignored, wrong values are extracted from message.

## [2.2.1]

### Fixed

- Ability to opt in/out at the subfield level.

### Internal

- Migrate from nosetest to pytest.
- Support for testing against Python 3.10.
- Ability to not run tests against all Ubuntu and Python releases.
  Useful if Appveyor images are broken.

## [2.2.0]

### Fixed

- Support arrays in json payload

### Enhancements

- total_wrap_around configuration option (#164)

## [2.1.0]

### Fixed

- Fixed 'HW generation' mode to pull data off queue and discard data that is too old.

### Enhancements

- Support payload types by topic. (#113)
- Support configuring reconnect time out options. (#123)
- Support arrays in json payload (#148)

### Beta Enhancements

- Option to create 'empty' loop packets when MQTT payloads arrive irregularly.

### Internal

- Improved logging.
- Tests cleaned up.
- Build cleanup.

## [2.0.0]

**IMPORTANT**

Most deprecated options have been removed.

For a list of options and replacements see, https://github.com/bellrichm/WeeWX-MQTTSubscribe/wiki/Options-removed-in-2.0.0

### Enhancements/Fixes

- Collect wind data across loop boundaries. (#102)
- Add conversion_error_to_none option.
- Add option to ignore message based on field value.
- Add option to use user defined functions to convert data. (#126)
- Support conditionally subscribing to topics.
- Support configuring additional observations and units. (#118)
- Log topics subscribed to at the informational level.
- Improve the exception logging.

### Fixed

- Fix problem when caching fields that are renamed.
- Ignore incoming data with a dateTime that is before the current interval start dateTime. (#121)
- Fix an error when shutting down MQTTSubscribeService when it was not enabled.
- Eliminate subscription to internal wind topic. (#119)

### Experimental

- Eliminated the need for 'use_topic_as_fieldname'. (#97)
- Collect observations across messages into a packet. (#103)

## [1.6.2]

**IMPORTANT**
- All depecated options are planned to removed in the next release, 2.0.0.
  For a list of options and replacements see, https://github.com/bellrichm/WeeWX-MQTTSubscribe/wiki/Options-removed-in-2.0.0

**IMPORTANT**

### Enhancements/Fixes

- Catch and log connection exceptions.
- Fix bug when logging connection failures.
- Add TLS support.
- Fixed console and file logging bug.
- Fixed bug when ignore_start_time is true (#92).
- Ensure password does not get logged.
- At startup, check that nececessay prerqs for convert data exists (#93).

### Internal

- Run tests against WeeWX master.
- Additional tests.
- Remove dependency on WeeWX when running unit tests. (Still necessary for integration tests.)
- Ability to run build locally.

## [1.6.1]

### Enhancements/Fixes

- Fixed the cacheing of archive record fields when using the new field configuration.
- Fixed the lookup of individual payloads when using the new field configuration.
  It will always use the full topic and the 'name = 'option must be used if only a portion is the WeeWX name.
- Fixed the MQTT native logging.
- Changed the example MessageCallbackProvider to be a simple XML parser.
- Added some unit tests for the example MessageCallbackProvider.

### Internal

- Improved the integration test environment.
- Improved the debugging environment.

## [1.6.0]

### Enhancements/Fixes

- Move the configuration of fields under the [[topics]] section (#72)
  This also deprecates the [[archive_field_cache]], full_topic_fieldname, and contains_total.
  Note, the existing configuration options can still be used; but they will be removed in a future release.
- Enable mapping the same incoming fieldname to a different WeeWX field based on MQTT message content.(#80)
- Log MQTT connect, disconnect, and subscription API information at the info level instead debug level.

## [1.5.3]

### Enhancements/Fixes

- Added support for ignoring fields (#63).
- Support mixed units in json and keyword payloads (#58).
- Support for full_topic_fieldname with json payload (#71).
- Support cacheing of archive record fields (service only) (#68)
- Fixed bug with nested json (#60).
- Fixed bug with wind data across multiple individual topics (#59).
- Fix driver defaulting the archive inal to 300 (#64).
- Cleaned up/improved logging.
- Add support for python 3.5.
- Add support back to WeeWX 3.7.1.

### Internal

- Better identification ('naming') of build jobs.
- Improved test infrastructure to make debugging tests easier.
- Improved the integration test infrastructure.
- Run tests against multiple versions of Ubuntu.
- Fixed sonar build error.

## [1.5.2]

### Internal

- Improved log messages to easily differentiate between loop and archive processing.
- Automate testing and code analysis.

## [1.5.1]

### Enhancements/Fixes

- Fixed bug with ignoring start and end times when queues are empty.

### Internal

- Migrated from optparse to argparse (#37).
- Improved linting support and additional linting cleanup.
- Added function testing.

## [1.5.0]

### Enhancements/Fixes

- Support fields that have cumulative values (#40).
- Support converting data to types other than float (#41).
- Fixed handling of wind data in 'individual' payloads (#44).
- When running standalone, an option to print the verdion (#46).

### Internal

- Remove dependency on six.
- Improved logging when running standalone.
- More consistent logging messages.
- Remove use of assertDictContainsSubset (it has been deprecated).
- Prototype functional testing.

## [1.4.0]

### Enhancements/Fixes

- Added support for custom date/time formats in the MQTT payload (#29).
- Fixed the log message when a callback throws an exception to include the callback name.
- Improved python 3 support.
- Additional documentation and comments.

Updates to make development and debugging easier.
- Fixed lint errors, resulting in more consistent formatted code.
- Improved support for developing with different versions of weewx and python.
- Cleanup when running/debugging in vs code.
- Created pubmqtt.py, a utility to publish test data.
- When running standalone, add host, topics, and callback method parameters to override the configuration file.
- Update mqtt_test.py to run without a configuration file and for a limited number of records.

## [1.3.0]

### Enhancements/Fixes

- Added support for nested/hierarchical json (#28).
  The delimiter between hierarchies can be chanhed with the flatten_delimiter option.
- Cleaned up the code.
- Cleaned up the development enviroment and added some documentation.

## [1.2.1]

### Enhancements/Fixes

- Fixed #30.
- Added ability to configure topic to subscribe to.

## [1.2.0]

### Enhancements/Fixes

- (ignore_start_time/ignore_end_time) Support ignoring the datetime that is in the MQTT payload.
- (use_server_time) Support using the WeeWX server datetime instead of the datetime in the MQTT payload.
- (adjust_start_time) Support adding MQTT data to the current packet when the MQTT is X seconds before the previous packet's datetime. This replaces the overlap option.
- (adjust_end_time) Support adding MQTT data to the current packet when the MQTT is X seconds after the
  current packet's datetime.

## [1.1.3]

### Enhancements/Fixes

- Skip packets that have datetime less than the datetime of the previous packet.

### Internal

- Eliminate the wind queue.
- Additional logging.

## [1.1.2]

### Enhancements/Fixes

- Added closePort method for shutting down the driver.
- Plumbed in QOS and persistent session code. This is experimental/educational and is not ready for use.

### Internal

- Finished logger class implementation.
- Cleaned up tests.

## [1.1.1]

### Enhancements/Fixes

- Better support for the on_message callback provider, including an example.

## [1.1.0]

### Enhancements/Fixes

- Support 'keyword' payload type. For example: (field1=value1, field2=value2).
- Support subscribing to multiple topics.
- Support using the full topic as the observation name with payload type 'individual'. This name can then be mapped to the appropriate WeeWX name.
- Improved/fixed handling of multi-level topics with payload type 'individual' so that the rightmost topic is the observation name.
- Improved/fixed the processing of wind data for payload type 'individual'.
- Support installing the service as an extension via wee_extension
- Support configuration the driver via wee_config.
- (BETA) Support message callback provider. Ability to replace the MQTT on_message callback with custom method.

### Internal

- Additional documentation.
- Added tests.
- Refactor to eliminate need for multiple inheritance.
- Improved management of the configuration data.
- Improved logging.
- Additional python 3 support.
