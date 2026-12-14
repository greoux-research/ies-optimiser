#!/usr/bin/env python3
"""Report investment bounds from an optimal result and its original case."""

import argparse
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys

from ies_optimiser import api
from ies_optimiser.fcn import Feas_atol, Feas_rtol


CAPACITIES = (
    ('generator', 'c_prod', 'l_prod', 'MW'),
    ('flex', 'c_strg', 'l_strg', 'MWh'),
    ('p2x', 'c_prod', 'l_prod', 'Q/h'),
    ('p2x', 'c_strg', 'l_strg', 'Q'),
)


def original_case(case_bytes, provenance):
    """Use canonical case identity when present, otherwise the historical file hash."""
    case = api.to_canonical(json.loads(case_bytes))
    if 'case_sha256' in provenance:
        data = json.dumps(case, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
        expected = provenance['case_sha256']
    else:
        data = case_bytes
        expected = provenance.get('input_sha256')
    if sha256(data).hexdigest() != expected:
        raise ValueError('the original case does not match the recorded input digest')
    return case


def tolerance(value, bound):
    return Feas_atol + Feas_rtol * max(1.0, abs(value), abs(bound))


def bound_side(value, lower, upper):
    low_tol, high_tol = tolerance(value, lower), tolerance(value, upper)
    if value < lower - low_tol or value > upper + high_tol:
        raise ValueError('optimised capacity lies outside its input bounds')
    if lower == upper:
        return 'coincident'
    at_lower = abs(value - lower) <= low_tol
    at_upper = abs(value - upper) <= high_tol
    if at_lower and at_upper:
        return 'both'
    if at_lower:
        return 'lower'
    if at_upper:
        return 'upper'
    return 'slack'


def capacity_bounds(case_bytes, result):
    """Return one report row per capacity, anchored to the verified original input."""
    if result['solver']['stat_succ'] != 1 or result['system']['accounting_ok'] is not True:
        raise ValueError('the report requires an optimal result with valid accounting')
    case = original_case(case_bytes, result['provenance'])
    rows = []
    for group, field, limits, unit in CAPACITIES:
        inputs = {asset['iden']: asset for asset in case[group]}
        outputs = {asset['iden']: asset for asset in result[group]}
        if inputs.keys() != outputs.keys() or len(outputs) != len(result[group]):
            raise ValueError(f'{group}: result and case asset identifiers differ')
        for name, asset in inputs.items():
            output = outputs[name]
            lower, upper = asset[limits]
            solution = output[field]
            if not isfinite(solution) or list(output[limits]) != list(asset[limits]):
                raise ValueError(f'{group}/{name}/{field}: invalid capacity or mismatched bounds')
            fixed = asset[field] != -1
            if fixed and solution != asset[field]:
                raise ValueError(f'{group}/{name}/{field}: fixed capacity differs from the original case')
            side = 'fixed' if fixed else bound_side(solution, lower, upper)
            raw = None if fixed else output.get(field + '_reduced_cost')
            if raw is not None and not isfinite(raw):
                raise ValueError(f'{group}/{name}/{field}: reduced cost is nonfinite')
            benefit = None
            if fixed:
                valuation = 'not_applicable'
            elif side in ('coincident', 'both'):
                valuation = 'ambiguous'
            elif raw is None:
                valuation = 'unavailable'
            elif side == 'upper' and raw > 0:
                valuation = 'sign_inconsistent'
            else:
                valuation = 'available'
                if side == 'upper':
                    benefit = abs(raw)
            rows.append({
                'asset_group': group, 'asset': name, 'capacity_field': field, 'unit': unit,
                'mode': 'fixed' if fixed else 'optimised',
                'solution': solution, 'lower_limit': lower, 'upper_limit': upper,
                'headroom': None if fixed else upper - solution, 'active_side': side,
                'raw_reduced_cost': raw, 'reduced_cost_unit': f'USD/{unit}' if unit != 'Q/h' else 'USD/(Q/h)',
                'upper_relaxation_local_benefit': benefit, 'valuation': valuation,
            })
    return rows


def show(value):
    return 'n/a' if value is None else f'{value:,.8g}'


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('case', type=Path, help='original input used for the solve')
    parser.add_argument('result', type=Path, help='saved optimal result')
    parser.add_argument('--json', action='store_true', help='write full machine-readable rows')
    args = parser.parse_args()
    try:
        rows = capacity_bounds(args.case.read_bytes(), json.loads(args.result.read_bytes()))
    except (OSError, KeyError, ValueError, TypeError, api.InputError) as error:
        print(f'cannot report capacity bounds: {error}', file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(rows, allow_nan=False))
        return 0
    print(f'{args.result}  Investment capacity bounds')
    print(f"{'Asset and field':<34} {'Unit':>5} {'Lower':>12} {'Upper':>12} {'Solution':>12} "
          f"{'Headroom':>12} {'Active':>11} {'Raw RC':>12} {'Upper benefit':>14}  Value status")
    for row in rows:
        label = f"{row['asset_group']}/{row['asset']}/{row['capacity_field']}"
        amounts = [show(row[key]) for key in ('lower_limit', 'upper_limit', 'solution', 'headroom')]
        raw, benefit = show(row['raw_reduced_cost']), show(row['upper_relaxation_local_benefit'])
        print(f"{label:<34} {row['unit']:>5} " + ' '.join(f'{v:>12}' for v in amounts)
              + f" {row['active_side']:>11} {raw:>12} {benefit:>14}  {row['valuation']}")
    print('Reduced costs and local benefits are USD per capacity unit over the modelled horizon.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
