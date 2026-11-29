#
#    Copyright (c) 2026 Rich Bell <bellrichm@gmail.com>
#
#    See the file LICENSE.txt for your full rights.
#
""" Generic, structure-only configuration validation for WeeWX extensions.

Checks a configobj section tree against a configobj 'configspec' known-keys
tree plus a deprecated-options map, accumulating error_msgs/warn_msgs. No
value/type checking, no defaults merging. Subclasses supply the section names
and any extension-specific hooks.
"""

# pylint: disable=too-many-arguments

WEEWX_COMMON_VERSION = '0.1.0'

# Bump when adding shared code consumers must have; each verifies it at import,
# so a stale copy fails loudly.
WEEWX_COMMON_API = (1, 0)


class ConfigValidator():  # pylint: disable=too-few-public-methods
    """ Reusable structural configuration validator. """

    # Structural knobs; subclasses override. None means "this extension has no such section".
    root_section = None
    spec_template_name = 'REPLACE_ME'
    required_sentinel = 'REPLACE_ME'
    templated_section_name = None
    reserved_subsection_name = None
    reserved_subsection_key = None
    nested_templated_section_name = None
    carve_out_sections = ()

    def validate(self, parent, hierarchy, section, *, section_configspec, section_deprecated_options, error_msgs, warn_msgs):
        """ Validate a configuration section."""
        hierarchy += f"{parent}-"
        for key, value in section.items():
            if key in section.sections:
                if key in section_deprecated_options and 'deprecated_msg' in section_deprecated_options[key]:
                    self._log_deprecated_option(key, section_deprecated_options, error_msgs, warn_msgs)
                continue

            self._check_items(key, value, hierarchy,
                              section_configspec=section_configspec,
                              section_deprecated_options=section_deprecated_options,
                              error_msgs=error_msgs,
                              warn_msgs=warn_msgs)

        self._validate_sections(parent, hierarchy, section,
                                section_configspec=section_configspec,
                                section_deprecated_options=section_deprecated_options,
                                error_msgs=error_msgs,
                                warn_msgs=warn_msgs)

    @staticmethod
    def _log_deprecated_option(option, section_deprecated_options, error_msgs, warn_msgs):
        if section_deprecated_options[option]['deprecated_severity'] == 'WARN':
            warn_msgs.append(section_deprecated_options[option]['deprecated_msg'])
        else:
            error_msgs.append(section_deprecated_options[option]['deprecated_msg'])

    def _check_items(self, key, value, hierarchy, *, section_configspec, section_deprecated_options, error_msgs, warn_msgs):
        if key not in section_configspec:
            if key in section_deprecated_options and 'deprecated_msg' in section_deprecated_options[key]:
                self._log_deprecated_option(key, section_deprecated_options, error_msgs, warn_msgs)
            else:
                error_msgs.append(f"Unknown option, {hierarchy}{key}.")
        elif value == self.required_sentinel:
            error_msgs.append(f"A value is required for {hierarchy}{key}.")
        elif key in section_deprecated_options and 'deprecated_msg' in section_deprecated_options[key]:
            self._log_deprecated_option(key, section_deprecated_options, error_msgs, warn_msgs)

    def _resolve_reserved_subsection_name(self, section, default=None):
        """ The reserved subsection name, honoring the override key in `section`. """
        name = self.reserved_subsection_name if default is None else default
        if self.reserved_subsection_key is None:
            return name
        return section.get(self.reserved_subsection_key, name)

    def _validate_sections(self, parent, hierarchy, section, *, section_configspec, section_deprecated_options, error_msgs, warn_msgs):
        for subsection in section.sections:
            if subsection == self.required_sentinel:
                error_msgs.append(f"A value is required for {hierarchy}{subsection}.")
            elif parent == self.templated_section_name and subsection != self.reserved_subsection_name:
                self._validate_templated_subsection(subsection,
                                                    hierarchy,
                                                    section[subsection],
                                                    section_configspec=section_configspec[self.spec_template_name],
                                                    section_deprecated_options=section_deprecated_options.get(self.spec_template_name, {}),
                                                    error_msgs=error_msgs,
                                                    warn_msgs=warn_msgs,
                                                    reserved_subsection_name=self._resolve_reserved_subsection_name(section))
            elif subsection not in section_configspec.sections:
                self._validate_unknown_subsection(parent, hierarchy, section, subsection,
                                                  section_configspec=section_configspec,
                                                  section_deprecated_options=section_deprecated_options,
                                                  error_msgs=error_msgs,
                                                  warn_msgs=warn_msgs)
            else:
                self.validate(subsection, hierarchy, section[subsection],
                              section_configspec=section_configspec[subsection],
                              section_deprecated_options=section_deprecated_options.get(subsection, {}),
                              error_msgs=error_msgs,
                              warn_msgs=warn_msgs)

    def _validate_unknown_subsection(self, parent, hierarchy, section, subsection, *,
                                     section_configspec, section_deprecated_options, error_msgs, warn_msgs):
        if subsection in self.carve_out_sections:
            return
        if parent == self.nested_templated_section_name:
            self._validate_nested_templated_subsection(parent, hierarchy, section, subsection,
                                                       section_configspec=section_configspec,
                                                       section_deprecated_options=section_deprecated_options,
                                                       error_msgs=error_msgs,
                                                       warn_msgs=warn_msgs)
            return
        if self.spec_template_name in section_configspec.sections:
            self.validate(subsection, hierarchy, section[subsection],
                          section_configspec=section_configspec[self.spec_template_name],
                          section_deprecated_options=section_deprecated_options.get(self.spec_template_name, {}),
                          error_msgs=error_msgs,
                          warn_msgs=warn_msgs)
        elif subsection not in section_deprecated_options:
            error_msgs.append(f"Unknown option, {hierarchy}{subsection}.")

    def _validate_nested_templated_subsection(self, parent, hierarchy, section, subsection, *,
                                              section_configspec, section_deprecated_options, error_msgs, warn_msgs):
        """ Hook: an unknown child of `nested_templated_section_name`.

        `subsection` is the child's name, `section[subsection]` its body. Append messages and/or
        call `self.validate(...)`. Default: no-op.
        """

    def _validate_templated_subsection(self, parent, hierarchy, section, *,
                                       section_configspec, section_deprecated_options,
                                       error_msgs, warn_msgs, reserved_subsection_name=None):
        """ Hook: a child of `templated_section_name`, other than the reserved one.

        `parent` is the child's name, `section` its body, `section_configspec` the spec node that
        describes one child. `reserved_subsection_name` is the reserved name for this child.
        Append messages and/or call `self.validate(...)`. Default: no-op.
        """


def validate_config(parent, hierarchy, section, *, section_configspec, section_deprecated_options, error_msgs, warn_msgs):
    """ Module-level entry point: validate a configuration section. """
    validator = ConfigValidator()
    return validator.validate(parent, hierarchy, section, section_configspec=section_configspec,
                              section_deprecated_options=section_deprecated_options, error_msgs=error_msgs,
                              warn_msgs=warn_msgs)


def apply_stop_on_validation_errors(config, error_msgs, *, warn_msgs=None, read=lambda c: c.get('stop_on_validation_errors', False),
                                    to_bool=bool, on_warn=None, on_error=None, raise_error=ValueError, format_error=str):
    """ Apply the 'stop_on_validation_errors' policy to validation output.

    warn_msgs are passed to on_warn. If error_msgs and the stop flag read from
    config is truthy, raise raise_error(format_error(joined_errors)); otherwise
    each error is passed to on_error. to_bool converts the read stop flag. """
    for msg in (warn_msgs or []):
        if on_warn is not None:
            on_warn(msg)

    if not error_msgs:
        return

    if to_bool(read(config)):
        raise raise_error(format_error('\n'.join(error_msgs)))

    for msg in error_msgs:
        if on_error is not None:
            on_error(msg)
