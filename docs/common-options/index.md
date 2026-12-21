---
title: Common Options
has_children: true
has_toc: true
nav_order: 2
---
## The `[MQTTSubscribeDriver]/[MQTTSubscribeService]` section

This configures the MQTT connection and any necessary WeeWX options.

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

The password for broker authentication.
When `send_username_without_password` is `false` or unset, set both `username` and `password`, or neither.
When the option is `true`, leave `password` unset or empty.
The default is unset.

### port

The port to connect to. The default  is `1883`.

### stop_on_validation_errors

Controls if validation errors raise an exception (stopping WeeWX from starting) or only logged.
Default is `false`.

### send_username_without_password

Set to `true` to send `username` without a password. Requires a non-empty `username`
and an absent or empty `password`. Use only when the broker supports username-only
authentication. A typical use is a broker that expects an API key in the `username` field.

```ini
username = YOUR_API_KEY
password =
send_username_without_password = true
```

When `false` or unset, the existing behavior is unchanged: set both `username` and
`password`, or neither. The username value is not logged in this mode. TLS behavior
is unchanged. The default is `false`.

### username

The username for broker authentication.
When `send_username_without_password` is `true`, this must be non-empty and `password` must be unset or empty.
Otherwise, set both `username` and `password`, or neither.
The default is unset; leave both unset when the broker allows anonymous access.

### wait_for_thread_shutdown

The time in seconds to wait for the logger thread to stop when shutting down.
The default is `10`.
