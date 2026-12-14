#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Gréoux Research (2024). IES Optimiser: a linear optimiser-based integrated energy system modelling environment. https://github.com/greoux-research/ies-optimiser

"""The IES Optimiser command line.

    ies-optimiser INPUT.json [name=value ...] [--profile-base DIR]
    ies-optimiser validate INPUT.json [name=value ...] [--profile-base DIR] [--json]
    ies-optimiser schema input|result|options
    ies-optimiser guide
    ies-optimiser run INPUT.json --output NEW_DIRECTORY [name=value ...] [--profile-base DIR] [--json]
    ies-optimiser verify DIRECTORY [--json]
    ies-optimiser --help | --version

'ies-optimiser' is the console command installed with the package; 'python -m ies_optimiser'
and, in a source checkout, 'python ies_optimiser.py' run the same command line.

The first form solves, as it always has. 'run' solves once into a new bundle,
'verify' checks a bundle without solving, and 'guide' prints the installed
modelling guide. 'validate' checks a case completely
-- structure, identifiers, references, topology, profiles (resolved and read),
hourly shortfall bounds and, for units that supply heat, the thermodynamics
(it runs the packaged executable, ies_optimiser/_bin/ies-optimiser-thermo) -- without building or solving the problem, and
writes no file. 'schema' prints the JSON Schema of the canonical input, result
or run options; it needs no case and no thermodynamics executable. A first
argument that is exactly 'validate', 'schema', 'guide', 'run' or 'verify' selects
that command; anything else is the solve form's input file.

Relative profile paths in INPUT.json resolve against INPUT.json's own
directory. --profile-base DIR resolves them against DIR instead (a relative DIR
is taken from the current directory); it is how an older input written with
repository-relative paths is run:  ies-optimiser old.json --profile-base /path/to/ies-optimiser
It is not a model option: it does not enter the result's file name or the
model, and is recorded in the result's provenance (profile_resolution).

Use the installed guide and schemas to prepare a study. Validate with the
same options before solving. The CLI uses the default GLOP solver. Run on a
fresh case copy: the direct solve writes beside the input and may replace an
existing result. Bundle verification checks saved integrity and consistency.
Check balances and accounts separately before comparing results.

With --json, validate, run and verify emit machine-readable outcomes on stdout.
Inspect the exit status and outcome before using any numbers.

Run options:
    carbon-constraint: kg CO2eq per MWh of annual primary electricity demand.
    non-served-power-constraint: cap on annual unmet electricity, as a share.
    hourly-coverage-floor: minimum share of each hour's electricity demand served;
        scalar, CSV path or comma-separated list, values in [0, 1] used as given.
        CSV paths resolve against the input file directory or --profile-base,
        never the working directory. A name without .csv needs a separator (./floors).

Exit status:
    0  solve: optimal and every accounting check passed (result written);
       run: bundle written and successful; verify: saved bundle verified
       validate: valid; schema, guide, --help, --version: printed
    1  input, options, profiles, configuration or thermodynamics refused
       (nothing written), or the solve did not reach an optimal solution
       (result written, status inside); validate: invalid
    3  solve/run: optimal, but an accounting check failed (result written)
"""

import json
import logging
import sys
from typing import Dict, List, Optional, Sequence, Tuple

from ies_optimiser import api, schemas
from ies_optimiser import fcn as u
from ies_optimiser.errors import IesOptimiserError, InputError

log = logging.getLogger('ies_optimiser')

# Recognised flags: name -> whether it takes a value.
FLAGS = {'--profile-base': True, '--json': False, '--output': True}


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run IES Optimiser on the command line's arguments; return the exit status."""
    logging.basicConfig(level=logging.INFO, format='%(message)s', stream=sys.stderr)
    args = list(sys.argv[1:] if argv is None else argv)

    if not args:
        log.error('Examples of a correct command line: \'ies-optimiser input.json\', '
                  '\'ies-optimiser validate input.json --json\', \'ies-optimiser schema input\' (\'ies-optimiser --help\' for more)')
        return 1
    if args[0] in ('-h', '--help') or (args[0] in ('validate', 'schema', 'guide', 'run', 'verify')
                                      and args[1:2] in (['-h'], ['--help'])):
        sys.stdout.write(__doc__ or '')
        return 0
    if args[0] == '--version':
        from ies_optimiser._install import version
        print('ies-optimiser ' + version())
        return 0
    if args[0] == 'schema':
        return schema(args[1:])
    if args[0] == 'guide':
        return guide(args[1:])
    if args[0] == 'run':
        return run_bundle(args[1:])
    if args[0] == 'verify':
        return verify_bundle(args[1:])
    if args[0] == 'validate':
        return validate(args[1:])
    return solve(args)


def solve(args: List[str]) -> int:
    """The solve form: INPUT.json [name=value ...] [--profile-base DIR]."""
    json_file = args[0]

    try:
        # Options and flags are validated before the input is read or anything
        # is solved, so a misspelt or malformed request fails at once.
        flags, option_args = split_flags(args[1:], allowed=('--profile-base',))
        opts = u.parse_options(option_args)
        profile_base = flags.get('--profile-base')
        config = u.RunConfig(profile_base=profile_base if isinstance(profile_base, str) else None)
        case = api.load_input(json_file)
        result = api.solve(case, options=opts, config=config, source=json_file)
    except IesOptimiserError as e:
        log.error('%s', e)
        return 1

    floor = result.document['provenance'].get('hourly_coverage_floor')
    api.write_result(result, api.output_path(json_file, opts,
                     floor_sha256=floor['values_sha256'] if floor else None))

    # A run that did not reach an optimal solution exits 1; the file is still
    # written and its status says why. An optimal solve whose accounts fail to
    # reconcile exits 3.
    if not result.optimal:
        return 1
    return 0 if result.accounting_ok else 3


def validate(args: List[str]) -> int:
    """validate INPUT.json [name=value ...] [--profile-base DIR] [--json]."""
    as_json = '--json' in args
    json_file = args[0] if args and not args[0].startswith('--') else None
    try:
        if json_file is None:
            raise InputError('validate needs an input file: ies-optimiser validate INPUT.json [--json]',
                             entity='command line', code='command.usage', layer='configuration')
        flags, option_args = split_flags(args[1:], allowed=('--profile-base', '--json'))
        opts = u.parse_options(option_args)
    except InputError as e:
        return _report_usage(e, json_file, as_json)
    profile_base = flags.get('--profile-base')
    config = u.RunConfig(profile_base=profile_base if isinstance(profile_base, str) else None)
    report = api.validate(json_file, options=opts, config=config)

    if as_json:
        document = {'command': 'validate', 'input': json_file}
        document.update(report.to_dict())
        print(json.dumps(document, indent=2))
    else:
        for d in report.diagnostics:
            log.error('%s [%s%s]', d, d.code, '' if d.path is None else ' at ' + d.path)
        state = 'valid' if report.valid else 'invalid'
        detail = ', '.join(k + ' ' + v for k, v in report.stages.items())
        print(json_file + ': ' + state + (' (' + report.format + ' format)' if report.format else '')
              + ' -- ' + detail)
    return 0 if report.valid else 1


def _report_usage(error: InputError, json_file: Optional[str], as_json: bool) -> int:
    if as_json:
        print(json.dumps({'command': 'validate', 'input': json_file, 'valid': False, 'format': None,
                          'stages': {}, 'diagnostics': [d.to_dict() for d in error.diagnostics],
                          'removed_fields': [], 'profile_resolution': {}}, indent=2))
    else:
        for d in error.diagnostics:
            log.error('%s', d)
    return 1


def schema(args: List[str]) -> int:
    """Print a shipped JSON Schema on stdout."""
    if len(args) != 1 or args[0] not in schemas.FILES:
        log.error('usage: ies-optimiser schema input|result|options')
        return 1
    sys.stdout.write(schemas.generate(args[0]))
    return 0


def guide(args: List[str]) -> int:
    """Print the guide belonging to this installed package."""
    if args:
        log.error('usage: ies-optimiser guide')
        return 1
    from importlib.resources import files
    sys.stdout.write(files('ies_optimiser').joinpath('assistant-guide.md').read_text(encoding='utf-8'))
    return 0


def _bundle_error(error: Exception, as_json: bool, command: str) -> int:
    from ies_optimiser.errors import Diagnostic
    diagnostics = (error.diagnostics if isinstance(error, IesOptimiserError) else
                   [Diagnostic(code='bundle.failed', layer='file', message=str(error))])
    if as_json:
        print(json.dumps({'command': command, 'outcome': 'input_invalid' if isinstance(error, IesOptimiserError)
                          else 'bundle_error', 'diagnostics': [d.to_dict() for d in diagnostics]}, indent=2))
    else:
        for diagnostic in diagnostics:
            log.error('%s [%s]', diagnostic, diagnostic.code)
    return 1


def run_bundle(args: List[str]) -> int:
    """Solve once and write a verified, portable directory."""
    from ies_optimiser import bundle
    as_json = '--json' in args
    try:
        if not args or args[0].startswith('--'):
            raise InputError('run needs an input file', entity='command line', code='command.usage',
                             layer='configuration')
        flags, option_args = split_flags(args[1:], allowed=('--output', '--profile-base', '--json'))
        if '--output' not in flags:
            raise InputError('run needs --output NEW_DIRECTORY', entity='command line', field='--output',
                             code='command.usage', layer='configuration')
        opts = u.parse_options(option_args)
        profile_base = flags.get('--profile-base')
        output = flags['--output']
        config = u.RunConfig(profile_base=profile_base if isinstance(profile_base, str) else None)
        assert isinstance(output, str)
        manifest = bundle.save_bundle(args[0], output, options=opts, config=config)
    except (IesOptimiserError, OSError, ValueError) as error:
        return _bundle_error(error, as_json, 'run')
    document = {'command': 'run', 'outcome': manifest['outcome'], 'status': manifest['status'],
                'bundle': str(flags['--output']), 'diagnostics': []}
    if as_json:
        print(json.dumps(document, indent=2))
    else:
        print(str(flags['--output']) + ': ' + manifest['outcome'] + ' (' + manifest['status'] + ')')
    return 0 if manifest['outcome'] == 'success' else 3 if manifest['outcome'] == 'accounting_failure' else 1


def verify_bundle(args: List[str]) -> int:
    """Check saved bundle consistency without solving."""
    from ies_optimiser import bundle
    as_json = '--json' in args
    try:
        if not args or args[0].startswith('--'):
            raise InputError('verify needs a bundle directory', entity='command line', code='command.usage',
                             layer='configuration')
        flags, rest = split_flags(args[1:], allowed=('--json',))
        if rest:
            raise InputError('verify takes one directory', entity='command line', code='command.usage',
                             layer='configuration')
        manifest = bundle.read_bundle(args[0])
    except (IesOptimiserError, OSError, ValueError) as error:
        return _bundle_error(error, as_json, 'verify')
    document = {'command': 'verify', 'verified': True, 'outcome': manifest['outcome'],
                'bundle': args[0], 'diagnostics': []}
    if as_json:
        print(json.dumps(document, indent=2))
    else:
        print(args[0] + ': verified (' + manifest['outcome'] + ')')
    return 0


def split_flags(args: Sequence[str], allowed: Sequence[str] = tuple(FLAGS)) -> Tuple[Dict[str, object], List[str]]:
    """Separate '--flag [VALUE]' / '--flag=VALUE' arguments from name=value options.

    Only the flags in `allowed` are recognised; a flag that takes a value takes
    one non-empty value, and each may be given once. Everything else is left
    for parse_options.
    """
    flags: Dict[str, object] = {}
    rest = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg.startswith('--'):
            name, eq, value = arg.partition('=')
            if name not in allowed:
                raise InputError('unknown flag \'' + name + '\' (recognised: ' + ', '.join(allowed) + ')',
                                 entity='command line', field=name, code='flag.unknown', layer='configuration')
            if not FLAGS[name]:
                if eq:
                    raise InputError('flag \'' + name + '\' takes no value', entity='command line', field=name,
                                     code='flag.value', layer='configuration')
                value = ''
            else:
                if not eq:
                    if i + 1 >= len(args):
                        raise InputError('flag \'' + name + '\' needs a value', entity='command line', field=name,
                                         code='flag.value', layer='configuration')
                    i += 1
                    value = args[i]
                if value == '':
                    raise InputError('flag \'' + name + '\' needs a value', entity='command line', field=name,
                                     code='flag.value', layer='configuration')
            if name in flags:
                raise InputError('flag \'' + name + '\' given more than once', entity='command line', field=name,
                                 code='flag.repeated', layer='configuration')
            flags[name] = value if FLAGS[name] else True
        else:
            rest.append(arg)
        i += 1
    return flags, rest
