#!/usr/bin/env python3
"""Compare raw and adjusted hourly storage flows from saved optimal results."""

import argparse
import json
from math import fsum, isfinite, sqrt
import sys


# Bound the correction for negative solver noise in grid and stored MWh.
FLOW_ATOL = 1e-6


def hourly(values, hours, label):
    if len(values) != hours or not all(isfinite(value) for value in values):
        raise ValueError(f'{label}: expected {hours} finite hourly values')
    return list(values)


def cancel_cycle(charge, discharge, efficiency):
    """Cancel opposing nonnegative flows and return the avoided losses."""
    cancelled = min(charge, discharge / efficiency)
    avoided = (1 - efficiency) * cancelled
    root = sqrt(efficiency)
    if charge and discharge and root * charge == discharge / root:
        # The stored-energy terms can tie exactly even when d / eta rounds below c.
        return 0.0, 0.0, avoided
    # Set the limiting side to exactly zero so applying this twice is a no-op.
    if cancelled == charge:
        return 0.0, max(0.0, discharge - efficiency * charge), avoided
    return charge - cancelled, 0.0, avoided


def totals(charge, discharge, root):
    charged, discharged = fsum(charge), fsum(discharge)
    return {
        'charge': charged,
        'discharge': discharged,
        'throughput': charged + discharged,
        'conversion_losses': (1 - root) * charged + ((1 - root) / root) * discharged,
    }


def storage_flows(doc):
    """Return a separate storage report. All quantities are in MWh."""
    if doc['solver']['stat_succ'] != 1 or doc['system']['accounting_ok'] is not True:
        raise ValueError('the report requires an optimal result with valid accounting')
    hours = doc['provenance']['hours']
    if type(hours) is not int or hours <= 0:
        raise ValueError('expected a positive recorded hourly horizon')
    surplus = hourly(doc['demand']['e']['surplus'], hours, 'electricity surplus')
    avoided = [0.0] * hours
    roundoff = [0.0] * hours
    stores = []
    for store in doc['flex']:
        name = store['iden']
        efficiency = store['round_trip_efficiency']
        if not 0 < efficiency <= 1:
            raise ValueError(f'{name}: round-trip efficiency must be in (0, 1]')
        root = sqrt(efficiency)
        charge = hourly(store['e_char'], hours, f'{name}.e_char')
        discharge = hourly(store['e_disc'], hours, f'{name}.e_disc')
        adjusted_charge = []
        adjusted_discharge = []

        for hour, (raw_c, raw_d) in enumerate(zip(charge, discharge, strict=True)):
            if raw_c < -FLOW_ATOL or raw_d < -FLOW_ATOL * root:
                raise ValueError(f'{name}: negative grid flow beyond roundoff at hour {hour}')
            c, d = max(0.0, raw_c), max(0.0, raw_d)
            new_c, new_d, loss = cancel_cycle(c, d, efficiency)
            adjusted_charge.append(new_c)
            adjusted_discharge.append(new_d)
            avoided[hour] += loss
            roundoff[hour] += (d - raw_d) - (c - raw_c)

        stores.append({
            'iden': name,
            'raw': {'charge_MWh': charge, 'discharge_MWh': discharge,
                    'totals_MWh': totals(charge, discharge, root)},
            'adjusted': {'charge_MWh': adjusted_charge, 'discharge_MWh': adjusted_discharge,
                         'totals_MWh': totals(adjusted_charge, adjusted_discharge, root)},
        })

    adjusted_surplus = [fsum(values) for values in zip(surplus, avoided, roundoff, strict=True)]

    def system_totals(view, electricity_surplus):
        return {
            **{key: fsum(store[view]['totals_MWh'][key] for store in stores)
               for key in ('charge', 'discharge', 'throughput', 'conversion_losses')},
            'electricity_surplus': fsum(electricity_surplus),
        }

    return {
        'view': 'storage flows and electricity surplus',
        'omitted': ['electricity-equivalent output', 'allocations', 'KPIs'],
        'stores': stores,
        'electricity_surplus': {
            'raw_MWh': surplus,
            'adjusted_MWh': adjusted_surplus,
            'avoided_cycle_losses_MWh': avoided,
            'negative_flow_roundoff_MWh': roundoff,
        },
        'raw_totals_MWh': system_totals('raw', surplus),
        'adjusted_totals_MWh': system_totals('adjusted', adjusted_surplus),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('paths', metavar='RESULT', nargs='+')
    parser.add_argument('--json', action='store_true', help='include the separate hourly arrays')
    args = parser.parse_args()
    reports = []
    for path in args.paths:
        try:
            with open(path, encoding='utf-8') as stream:
                report = storage_flows(json.load(stream))
        except (OSError, KeyError, TypeError, ValueError, ArithmeticError) as error:
            print(f'{path}: cannot report storage flows: {error}', file=sys.stderr)
            return 1
        if args.json:
            reports.append({'source': path, **report})
            continue
        print(f'{path}  Storage reporting view (MWh)')
        print(f"{'Quantity':<28} {'Raw':>15} {'Adjusted':>15}")
        for key, raw in report['raw_totals_MWh'].items():
            print(f"{key.replace('_', ' '):<28} {raw:15,.6f} {report['adjusted_totals_MWh'][key]:15,.6f}")
        surplus = report['electricity_surplus']
        print(f"Extra surplus from avoided cycle losses: {fsum(surplus['avoided_cycle_losses_MWh']):,.6f} MWh")
        noise = fsum(surplus['negative_flow_roundoff_MWh'])
        if noise:
            print(f'Additional surplus change from negative flow roundoff: {noise:.9g} MWh')
        print('Electricity-equivalent output, allocations and KPIs omitted from this view.')
    if args.json:
        print(json.dumps(reports, allow_nan=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
