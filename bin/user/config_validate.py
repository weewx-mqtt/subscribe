#
#    Copyright (c) 2026 Rich Bell <bellrichm@gmail.com>
#
#    See the file LICENSE.txt for your full rights.
#
""" Generic, structure-only configuration validation.

Checks a configobj section tree against a configobj 'configspec' known-keys
tree plus a deprecated-options map, accumulating error_msgs/warn_msgs. No
value/type checking, no defaults merging. Subclasses supply the section names
and any extension-specific hooks.
"""

# pylint: disable=too-many-arguments

from configobj import validate as configobj_validate


class ConfigValidator():  # pylint: disable=too-few-public-methods
    """ Reusable structural configuration validator.

    A base class: subclasses supply the section names and override the hooks. """

    # Structural knobs; subclasses override. None means "this extension has no such section".
    root_section = None                        # used to resolve spec paths
    spec_template_name = 'REPLACE_ME'          # a node in the spec, never in the config
    required_sentinel = 'REPLACE_ME'           # value or subsection name meaning "must be replaced"
    templated_section_name = None              # config section whose subsection names the spec cannot know
    reserved_subsection_name = None            # the subsection in a templated section that is not templated
    reserved_subsection_key = None             # key in a templated section that overrides reserved_subsection_name
    nested_templated_section_name = None       # templated section nested in a templated subsection
    carve_out_sections = ()                    # subsection names not structurally checked (semantic checks elsewhere)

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
                self.validate(subsection,
                              hierarchy,
                              section[subsection],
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
            self.validate(subsection,
                          hierarchy,
                          section[subsection],
                          section_configspec=section_configspec[self.spec_template_name],
                          section_deprecated_options=section_deprecated_options.get(self.spec_template_name, {}),
                          error_msgs=error_msgs,
                          warn_msgs=warn_msgs)
        elif subsection not in section_deprecated_options:
            error_msgs.append(f"Unknown option, {hierarchy}{subsection}.")

    def _validate_nested_templated_subsection(self, parent, hierarchy, section, subsection, *,
                                              section_configspec, section_deprecated_options, error_msgs, warn_msgs):
        """ Hook: called by `_validate_unknown_subsection` when
        `parent == self.nested_templated_section_name` for a subsection not in `section_configspec`,
        not `required_sentinel`, and not in `self.carve_out_sections`, before the
        `spec_template_name`/unknown-option fallback. `subsection` is a user-chosen name;
        `section[subsection]` is its body. Append to `error_msgs`/`warn_msgs` or call
        `self.validate(...)`. Default no-op. """

    def _validate_templated_subsection(self, parent, hierarchy, section, *,
                                       section_configspec, section_deprecated_options,
                                       error_msgs, warn_msgs, reserved_subsection_name=None):
        """ Hook: called by `_validate_sections` for each `subsection` when
        `parent == self.templated_section_name and subsection != self.reserved_subsection_name`
        (user-chosen subsection names; `subsection == self.required_sentinel` handled first).
        `section_configspec` is `section_configspec[self.spec_template_name]`; `section_deprecated_options`
        is `...get(self.spec_template_name, {})`. `reserved_subsection_name` is the reserved name after
        any override from the enclosing section's `reserved_subsection_key`. `parent` = `subsection`;
        `hierarchy` already ends with `<templated section name>-`. Append to `error_msgs`/`warn_msgs`
        or call `self.validate(...)`. Default no-op. """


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

def apply_value_type_validation(section, typed_checks, *, error_msgs, hierarchy='', validator=None, value_error_format=None):
    """ Additional, opt-in value-type validation (configobj.validate) on top of structural checks.

    typed_checks: {key: configobj.validate check string} for scalar keys in `section`.
    Layer-1 (apply/ConfigValidator.validate) is unchanged; 'REPLACE_ME'/'NOT_SET' sentinels and
    unknown keys are not type-checked here. Appends formatted errors; does not raise. """
    if validator is None:
        validator = configobj_validate.Validator()
    if value_error_format is None:
        value_error_format = _value_error_formatter(hierarchy)

    for key, check in typed_checks.items():
        _check_value_type(section, key, check,
                          error_msgs=error_msgs,
                          validator=validator,
                          value_error_format=value_error_format)


def _value_error_formatter(hierarchy):
    """ Build the default error formatter, closing over the hierarchy prefix. """
    def format_error(key, value, check, error):
        return f"Invalid value for {hierarchy}{key}: {value!r} ({check}): {error}"
    return format_error


def _check_value_type(section, key, check, *, error_msgs, validator, value_error_format):
    """ Type-check one scalar key, appending a formatted error on failure. """
    if key not in section or key in section.sections:
        return
    value = section[key]
    if value in ('REPLACE_ME', 'NOT_SET'):
        return
    try:
        validator.check(check, value)
    except (configobj_validate.VdtTypeError,
            configobj_validate.VdtValueError,
            configobj_validate.VdtMissingValue,
            configobj_validate.VdtParamError,
            configobj_validate.VdtUnknownCheckError) as error:
        error_msgs.append(value_error_format(key, value, check, error))
