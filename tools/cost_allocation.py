#!/usr/bin/env python3
"""Compare pooled and dedicated/shared annual costs in saved IES Optimiser results.

    python tools/cost_allocation.py RESULT.ies-optimiser.json [RESULT ...]

The report uses the saved electricity-equivalent shares for the shared
resource pool. Shortage penalties are shown separately in both views.
"""

import argparse
import json
from math import fsum
import sys


def cost_allocation(doc):
    """Report annual resource costs in USD using the saved allocation shares."""
    if doc['solver']['stat_succ'] != 1 or doc['system']['accounting_ok'] is not True:
        raise ValueError('the report requires an optimal result with valid accounting')
    system = doc['system']

    processes = {}
    for process in doc['p2x']:
        name = process['iden']
        if name in processes:
            raise ValueError(f'duplicate process {name!r}')
        # A process's entire non-energy bill leaves the shared pool, even
        # when it has no active owner or it produced nothing.
        processes[name] = {
            'owner': None,
            'fixed_plant': process['c_prod'] * process['fix_cost_prod'],
            'fixed_storage': process['c_strg'] * process['fix_cost_strg'],
            'variable': fsum(process['x_prod']) * process['var_cost_prod'],
        }
        costs = processes[name]
        costs['resource_cost'] = fsum((costs['fixed_plant'], costs['fixed_storage'], costs['variable']))

    total_cost = system['cost']
    dedicated_pool = fsum(p['resource_cost'] for p in processes.values())
    shared_pool = total_cost - dedicated_pool
    defined = system['allocation_defined']

    def row(demand, names=()):
        active = demand['total'] > 0
        accounts = demand['accounts'] if active else (demand.get('accounts') or {})
        dedicated = fsum(processes[name]['resource_cost'] for name in names)
        share = accounts.get('allocation_share')
        shared = share * shared_pool if defined and active else 0.0
        return {
            'demand': demand['iden'],
            'active': active,
            'allocation_share': share,
            'dedicated': dedicated,
            'shared': shared,
            'resource_cost': fsum((dedicated, shared)),
            'legacy_resource_cost': accounts.get('resource_cost'),
            'legacy_cost_kpi': demand['kpis']['cost'],
            'legacy_emissions': accounts.get('emissions'),
            'shortage_penalty': accounts['shortage_penalty'] if active else 0.0,
        }

    electricity = row(doc['demand']['e'])
    products = []
    for demand in doc['demand']['x']:
        names = demand['supply_sources'] if demand['total'] > 0 else ()
        for name in names:
            if processes[name]['owner'] is not None:
                raise ValueError(f'process {name!r} is referenced more than once by active product demands')
            processes[name]['owner'] = demand['iden']
        products.append(row(demand, names))

    legacy_unallocated = system['unallocated']
    unowned = fsum(p['resource_cost'] for p in processes.values() if p['owner'] is None)
    unallocated_shared = legacy_unallocated['share'] * shared_pool if defined else shared_pool
    unallocated = {
        'allocation_share': legacy_unallocated['share'],
        'dedicated': unowned,
        'shared': unallocated_shared,
        'resource_cost': fsum((unowned, unallocated_shared)),
        'legacy_resource_cost': legacy_unallocated['cost'],
        'legacy_emissions': legacy_unallocated['emis'],
    }
    demands = [electricity, *products]
    allocated = fsum(d['resource_cost'] for d in demands)
    residual = abs(fsum((allocated, unallocated['resource_cost'], -total_cost)))
    if not residual <= 1e-6 + 1e-9 * max(1.0, abs(total_cost)):
        raise ValueError('allocated and unallocated expenditure do not reconcile to system resource cost')

    return {
        'system_resource_cost': total_cost,
        'dedicated_pool': dedicated_pool,
        'shared_pool': shared_pool,
        'allocated_resource_cost': allocated,
        'legacy_allocated_resource_cost': system['allocated']['cost'],
        'shortage_penalty': fsum(d['shortage_penalty'] for d in demands),
        'electricity': electricity,
        'products': products,
        'unallocated': unallocated,
        'processes': processes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('paths', metavar='RESULT', nargs='+')
    args = parser.parse_args()
    for path in args.paths:
        try:
            with open(path, encoding='utf-8') as stream:
                report = cost_allocation(json.load(stream))
        except (OSError, KeyError, TypeError, ValueError) as error:
            print(f'{path}: cannot report cost allocation: {error}', file=sys.stderr)
            return 1
        print(f'{path}  Annual USD')
        print(f"{'Demand':<28} {'Legacy pooled':>15} {'Dedicated':>15} {'Shared':>15} "
              f"{'New total':>15} {'Shortage':>15}")
        for item in [report['electricity'], *report['products'], report['unallocated']]:
            label = item.get('demand', 'Unallocated')
            if not item.get('active', True):
                label += ' (inactive)'
            values = [item['legacy_resource_cost'], item['dedicated'], item['shared'],
                      item['resource_cost'], item.get('shortage_penalty')]
            amounts = ['n/a' if v is None else f'{v:,.2f}' for v in values]
            print(f"{label:<28} " + ' '.join(f'{amount:>15}' for amount in amounts))
        print(f"System resource cost {report['system_resource_cost']:,.2f} USD, "
              f"shortage penalties {report['shortage_penalty']:,.2f} USD")
    return 0


if __name__ == '__main__':
    sys.exit(main())
