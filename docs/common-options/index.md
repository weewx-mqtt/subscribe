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

The password for broker authentication. Leave it unset or empty for anonymous or
username-only authentication. The default is unset.

### port

The port to connect to. The default  is `1883`.

### stop_on_validation_errors

Controls if validation errors raise an exception (stopping WeeWX from starting) or only logged.
Default is `false`.

### username

The username for broker authentication. When set without a password, for example
when using an API key, it is sent on its own and hidden in configuration logs.
The default is unset. Leave both credentials unset for anonymous access.

### wait_for_thread_shutdown

The time in seconds to wait for the logger thread to stop when shutting down.
The default is `10`.
