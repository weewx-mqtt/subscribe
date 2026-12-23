---
title: Common Options
has_children: true
has_toc: true
nav_order: 2
---
## The `[MQTTSubscribeDriver]/[MQTTSubscribeService]` section

This configures the MQTT connection and any necessary WeeWX options.

### Authentication

Choose the credentials supported by the broker:

| Authentication | `username` | `password` |
| --- | --- | --- |
| Anonymous | Unset | Unset |
| Username only | Set (for example, an API key) | Unset or empty |
| Username and password | Set | Set |

For username-only authentication, for example:

```ini
username = YOUR_API_KEY
password =
```

The extension hides the username in its configuration logs when used without a password.
An API key remains a secret: protect the configuration file and use TLS to protect
credentials in transit.

Previously, a username without a password resulted in an anonymous connection attempt,
it is now sent to the broker. The broker must support the chosen authentication mode.

### enable

Set to `false` to disable the service. This is only used by the service. The default is `true`.

### host

The MQTT server. The default is `localhost`.

### keepalive

Maximum period in seconds allowed between communications with the broker. The default is `60`.

### max_delay

**Coming soon.**
The maximum time in seconds that the client will wait before trying to reconnect.
The default is 120.

### min_delay

**Coming soon.**
The minimum time in seconds that the client will wait before trying to reconnect.
The default is 1.

### password

The password for broker authentication. Leave it unset or empty for anonymous or
username-only authentication. The default is unset.

### port

The port to connect to. The default  is `1883`.

### stop_on_validation_errors

Controls if validation errors raise an exception (stopping WeeWX from starting) or only logged.
Default is `false`.

### username

The username for broker authentication. When set without a password, the username is
sent on its own. The default is unset; leave both credentials unset for anonymous access.

### wait_for_thread_shutdown

The time in seconds to wait for the logger thread to stop when shutting down.
The default is `10`.
