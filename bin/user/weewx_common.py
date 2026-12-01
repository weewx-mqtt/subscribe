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

Also owns the generic configure-mode actions (add-from, update-from, replace-with,
remove, export, print-configspec, create-example, validate) shared by the
extensions that expose a standalone configurator.
"""

import argparse
import os

import configobj

from weeutil.config import conditional_merge, deep_copy, merge_config
from weeutil.weeutil import move_with_timestamp
from weeutil.weeutil import to_bool as weeutil_to_bool


# pylint: disable=too-many-arguments

WEEWX_COMMON_VERSION = '0.2.0'

# Bump when adding shared code consumers must have; each verifies it at import,
# so a stale copy fails loudly.
WEEWX_COMMON_API = (1, 2)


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


class Configurator():  # pylint: disable=too-many-instance-attributes
    """ Configure the WeeWX configuration file of an extension. """

    description = '''
Run the WeeWX extension in configure mode.
Configure mode provides utilities that make the extension easier to configure.
See the extension documentation for more information.
'''

    @classmethod
    def add_common_options(cls, parser, conf_option='--conf', conf_required=True, enable_option=False):
        """ Add the common configure options to a parser.

        The action options live in a mutually exclusive group; --top-level,
        --output and --no-backup are parser level. --enable is opt-in per
        extension, for the service subcommand that takes it.
        """
        configure_group = parser.add_mutually_exclusive_group(required=False)
        # The flag name is the extension's choice; the namespace attribute stays 'conf', which is
        # what the shared actions read.
        parser.add_argument(conf_option, dest='conf', required=conf_required, help="The WeeWX configuration file. Typically weewx.conf.")

        configure_group.add_argument("--add-from",
                                     help="The configuration that will add to (but not update existing settings) the existing configuration.")
        configure_group.add_argument("--export",
                                     help="Export the existing configuration.")
        configure_group.add_argument("--print-configspec",
                                     help="Write the configspec to a file.")
        configure_group.add_argument("--remove", action="store_true", dest="remove",
                                     help="Remove the configuration section from '--conf'.")
        configure_group.add_argument("--replace-with",
                                     help="The configuration that will replace the existing configuration.")
        configure_group.add_argument("--update-from",
                                     help="The configuration that will update (and add to) the existing configuration.")
        configure_group.add_argument("--validate", action="store_true", dest="validate",
                                     help="Validate the configuration file.")

        parser.add_argument("--top-level", action="store_true", dest="top_level",
                            help="Use the complete input configuration as the section configuration.")
        parser.add_argument("--no-backup", action="store_true", default=False,
                            help="When updating the WeeWX configuration (--conf), do not back it up.")
        parser.add_argument("--output",
                            help="Instead of updating the WeeWX configuration (--conf), write it to this file.")
        if enable_option:
            parser.add_argument("--enable", dest="enable",
                                help="Enable/Disable the service.")

        return parser

    @classmethod
    def add_parsers(cls, parser, subcommand='configure', enable_types=()):
        """ Add the configure subparser to a parser.

        Extensions whose service takes --enable pass it as one of the type
        subparsers, so only that subcommand carries the flag.
        """
        subparsers = parser.add_subparsers(dest='command')
        command_parser = subparsers.add_parser(subcommand,
                                               description=cls.description,
                                               formatter_class=argparse.RawDescriptionHelpFormatter)
        cls.add_common_options(command_parser)
        if enable_types:
            type_subparsers = command_parser.add_subparsers(dest='type')
            for enable_type in enable_types:
                type_parser = type_subparsers.add_parser(enable_type)
                cls.add_common_options(type_parser, enable_option=True)
        return command_parser

    @classmethod
    def build_parser(cls) -> argparse.ArgumentParser:
        """ Build the standalone configure parser. """
        parser = argparse.ArgumentParser(prog=f'{cls.__name__}', description=cls.description)
        cls.add_parsers(parser)
        return parser

    def __init__(self, parser, options, *, section=None, config_spec=None, default_config=None, validate_section=None):
        self.parser = parser
        self.options = options
        self.section = section
        self.config_spec = config_spec
        self.default_config = default_config
        self.validate_section = validate_section

        self.action = None
        self.enable = None
        self.config_input_dict = None
        self.config_dict = None
        self.config_output_path = None
        self.no_backup = False

        if getattr(options, 'type', None) and getattr(options, 'create_example', None):
            self.parser.error("Either '<type>' or '--create-example' is required.")

        # An extension's parser may not define every optional flag (a create-example-only parser,
        # for one), so only check the options that are present.
        self._check_mutually_exclusive_options(getattr(options, 'output', None), 'output', options, parser)
        self._check_mutually_exclusive_options(getattr(options, 'no_backup', False), 'no-backup', options, parser)
        if getattr(options, 'enable', None) is not None:
            self._check_mutually_exclusive_options(options.enable, 'enable', options, parser)

        self.no_backup = bool(getattr(options, 'no_backup', False))

        self._setup_subcommand(self.parser, options)

    @staticmethod
    def _check_mutually_exclusive_options(option, option_name, options, parser):
        """ A write-back or validation action cannot be combined with an export-style action. """
        if option:
            if getattr(options, 'export', None):
                parser.error(f"'--{option_name}' is mutually exclusive with '--export'.")
            if getattr(options, 'print_configspec', None):
                parser.error(f"'--{option_name}' is mutually exclusive with '--print-configspec'.")
            if getattr(options, 'validate', None):
                parser.error(f"'--{option_name}' is mutually exclusive with '--validate'.")

    def _setup_subcommand(self, parser, options):
        """ Load the configuration, select the action and load the action's input. """
        conf_path = getattr(options, 'conf', None)
        if conf_path:
            config_path = os.path.abspath(conf_path)
            self.config_dict = configobj.ConfigObj(config_path, encoding='utf-8', file_error=True)

        config_input = self._select_action(options)

        if getattr(options, 'create_example', None):
            self.action = '--create-example'
            self.config_output_path = os.path.abspath(options.create_example)

        # --enable belongs to the extension's service, whether or not it is a subcommand type.
        if getattr(options, 'enable', None) is not None:
            self.enable = weeutil_to_bool(options.enable)
            if self.config_output_path is None and conf_path:
                self.config_output_path = os.path.abspath(conf_path)

        if getattr(options, 'output', None):
            self.config_output_path = os.path.abspath(options.output)

        if config_input:
            self.config_input_dict = self._load_config_input(parser, options, config_input)

    def _select_action(self, options):
        """ Select the configure action from the options. Returns the input configuration, if any. """
        config_input = None
        conf_path = os.path.abspath(options.conf) if getattr(options, 'conf', None) else None
        if getattr(options, 'add_from', None):
            self.action = '--add-from'
            config_input = options.add_from
            self.config_output_path = conf_path
        elif getattr(options, 'export', None):
            self.action = '--export'
            config_input = conf_path
            self.config_output_path = os.path.abspath(options.export)
        elif getattr(options, 'print_configspec', None):
            self.action = '--print-configspec'
            self.config_output_path = os.path.abspath(options.print_configspec)
        if getattr(options, 'remove', None):
            self.action = '--remove'
            config_input = conf_path
            self.config_output_path = conf_path
        if getattr(options, 'replace_with', None):
            self.action = '--replace-with'
            config_input = options.replace_with
            self.config_output_path = conf_path
        if getattr(options, 'validate', None):
            self.action = '--validate'
            config_input = conf_path
        if getattr(options, 'update_from', None):
            self.action = '--update-from'
            config_input = options.update_from
            self.config_output_path = conf_path

        return config_input

    def _load_config_input(self, _parser, options, config_input):
        """ Load the configuration that is the input to the action. """
        config_input_path = os.path.abspath(config_input)
        config_input_dict = configobj.ConfigObj(config_input_path, encoding='utf-8', file_error=True)
        if getattr(options, 'top_level', False):
            if len(config_input_dict.sections) > 1:
                self.parser.error(f"When specifying '--top-level', only one top level section is allowed. Found {config_input_dict.sections}.")
            return deep_copy(config_input_dict[config_input_dict.sections[0]])

        if self.section not in config_input_dict:
            self.parser.error(f"Section '{self.section}' not found in '{config_input_path}'.")
        return deep_copy(config_input_dict[self.section])

    def run(self, options=None, out=None, err=None) -> int:
        """ Run the selected configure action; return the process exit code. """
        if options is not None:
            self.options = options
            self._setup_subcommand(self.parser, options)
        options = self.options

        if self.section is None and self.action not in (None, '--create-example', '--print-configspec') \
                and not getattr(options, 'type', None) and not getattr(options, 'create_example', None):
            self.parser.error("Either a configuration section or '--create-example' is required.")

        if self.action == '--validate':
            return self._validate(out=out, err=err)

        if self.action == '--export':
            return self._export()

        if self.action == '--create-example':
            self._write_config(self.default_config, '--create-example')
            return 0

        if self.action == '--print-configspec':
            self._write_config(self.config_spec, '--print-configspec')
            return 0

        return self._update_config()

    def _write_config(self, config, action):
        """ Write the example or the spec; missing one is a programming error, not a user error. """
        if config is None:
            raise ValueError(f"No configuration is registered for '{action}'.")
        config.filename = self.config_output_path
        config.write()

    def _export(self) -> int:
        """ Export the configuration section to the output file. """
        export_dict = {}
        export_dict[self.section] = self.config_dict[self.section]
        export_config = configobj.ConfigObj(export_dict)
        export_config.filename = self.config_output_path
        export_config.write()
        return 0

    def _update_config(self) -> int:
        """ Apply the action and write the updated configuration. """
        self._update()

        if self.enable is not None and self.section is not None:
            self.config_dict[self.section]['enable'] = self.enable

        if os.path.exists(self.config_output_path) and not self.no_backup:
            _ = move_with_timestamp(self.config_output_path)

        self.config_dict.filename = self.config_output_path
        self.config_dict.write()
        return 0

    def _update(self):
        """ Apply the selected update action to the configuration. """
        if self.action == '--add-from':
            conditional_merge(self.config_dict[self.section], self.config_input_dict)
        elif self.action == '--remove':
            del self.config_dict[self.section]
        elif self.action == '--replace-with':
            self.config_dict[self.section] = self.config_input_dict
        elif self.action == '--update-from':
            merge_config(self.config_dict[self.section], self.config_input_dict)

    def _validate(self, out=None, err=None) -> int:
        """ Validate the loaded configuration section; return 0 or 1. """
        error_msgs = []
        warn_msgs = []
        self.validate_section(self.section, self.config_input_dict, error_msgs=error_msgs, warn_msgs=warn_msgs)
        for msg in warn_msgs:
            self._print_message(err, msg)
        for msg in error_msgs:
            self._print_message(out, msg)
        return 1 if error_msgs else 0

    @staticmethod
    def _print_message(out, msg):
        """ Print a validation message to the configured stream. """
        if out is not None:
            out.write(f'{msg}\n')
        else:
            print(msg)


def main(argv=None) -> int:
    """ Run the standalone configurator from the command line. """
    parser = Configurator.build_parser()
    options = parser.parse_args(argv)
    configurator = Configurator(parser, options)
    return configurator.run(options)
