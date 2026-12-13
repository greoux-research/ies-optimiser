#!/usr/bin/env python3
"""Check an optimal IES Optimiser result independently of the model package.

    python tools/check_invariants.py RESULT.ies-optimiser.json [...]

Recompute physical balances and bookkeeping from echoed inputs, verified
profiles and raw hourly series. An unavailable input fails the affected check.
Feasibility tolerances are 1e-6 + 1e-7 times the scale of the quantity
in its own units, with a minimum scale of one. Bookkeeping keeps its
separate relative 1e-9 and absolute 1e-6 tolerances.
"""

import bz2
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sys

import numpy as np


FLOOR = 'hourly-coverage-floor'


def tolerance(scale):
    return 1e-6 + 1e-7 * np.maximum(1.0, np.abs(scale))


def series(values, hours, field):
    data = np.asarray(values, dtype=float)
    if data.shape != (hours,) or not np.isfinite(data).all():
        raise ValueError(f'{field}: expected {hours} finite hourly values')
    return data


def verified_bytes(path, digest):
    if not isinstance(path, str) or not os.path.isabs(path) or not digest:
        raise ValueError('missing recorded absolute path or SHA-256')
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f'SHA-256 mismatch for {path!r}')
    return raw


def profile_shape(spec, provenance, hours):
    if spec == '':
        return np.ones(hours)
    if isinstance(spec, str):
        files = provenance.get('profile_files')
        stamp = files.get(spec) if isinstance(files, dict) else None
        if not isinstance(stamp, dict):
            raise ValueError(f'no recorded source for {spec!r}')
        digest = stamp.get('sha256')
        digests = provenance.get('profiles_sha256')
        if not isinstance(digests, dict) or digests.get(spec) != digest:
            raise ValueError(f'conflicting profile SHA-256 records for {spec!r}')
        path = stamp.get('resolved')
        raw = verified_bytes(path, digest)
        if path.endswith('.gz'):
            raw = gzip.decompress(raw)
        elif path.endswith('.bz2'):
            raw = bz2.decompress(raw)
        spec = np.loadtxt(io.BytesIO(raw), ndmin=1)
    data = series(spec, hours, 'profile')
    peak = data.max()
    if (data < 0).any() or peak <= 0:
        raise ValueError('profile must be non-negative with a positive sum')
    return data / peak


def effective_floor(provenance, hours):
    """Check the recorded effective series and, for CSVs, its source bytes."""
    options = provenance['options']
    if FLOOR not in options and 'hourly_coverage_floor' not in provenance:
        return None
    stamp = provenance.get('hourly_coverage_floor')
    if FLOOR not in options or not isinstance(stamp, dict):
        raise ValueError('missing effective values or origin')
    raw_values = options[FLOOR]
    values = series(raw_values, hours, FLOOR)
    if not isinstance(raw_values, list) or any(type(v) not in (int, float) for v in raw_values):
        raise ValueError('effective values must be a list of numbers')
    if ((values < 0) | (values > 1)).any():
        raise ValueError('effective values outside [0, 1]')
    digest = hashlib.sha256((values + 0.0).astype('<f8').tobytes()).hexdigest()
    if digest != stamp.get('values_sha256'):
        raise ValueError('effective values SHA-256 mismatch')
    form = stamp.get('form')
    if form == 'scalar':
        if type(stamp.get('declared')) not in (float, int) or not np.all(values == stamp['declared']):
            raise ValueError('effective values differ from the declared scalar')
    elif form == 'csv':
        raw = verified_bytes(stamp.get('resolved'), stamp.get('file_sha256'))
        table = np.loadtxt(io.BytesIO(raw), ndmin=2)
        if table.shape != (hours, 1) or not np.array_equal(values, table[:, 0]):
            raise ValueError('effective values differ from the recorded CSV')
    elif form != 'list':
        raise ValueError('unknown floor origin')
    return values


def original_case(provenance):
    """A matching source can distinguish fixed capacities from decisions."""
    if provenance.get('source_matches_case') is not True:
        return {}
    raw = verified_bytes(provenance.get('input_resolved'), provenance.get('input_sha256'))
    return json.loads(raw)


def check(path):
    fails, notes = [], []
    try:
        with open(path, encoding='utf-8') as file:
            result = json.load(file)
        json.dumps(result, allow_nan=False)
        if result['solver']['stat_status'] != 'optimal' or result['solver']['stat_succ'] != 1:
            return ['solver not optimal'], notes, None, None
        cost, emissions = check_result(result, fails, notes)
    except (OSError, KeyError, TypeError, ValueError, IndexError, ArithmeticError) as error:
        return fails + [f'result could not be checked: {error}'], notes, None, None
    return fails, notes, cost, emissions


def check_result(result, fails, notes):
    provenance = result['provenance']
    hours = provenance['hours']
    if type(hours) is not int or hours <= 0:
        raise ValueError('provenance.hours must be a positive integer')
    closed = provenance.get('storage_closes_the_year')
    if type(closed) is not bool and (result['flex'] or result['p2x']):
        fails.append('terminal closure unverified: missing or invalid storage_closes_the_year')
    zero = np.zeros(hours)

    def need(condition, message):
        if not condition:
            fails.append(message)

    def limit(residual, scale, message, *, tolerance_multiplier=1.0):
        violated = np.flatnonzero(residual > tolerance_multiplier * tolerance(scale))
        if violated.size:
            fails.append(f'{message} (hour {violated[0]})')

    def hourly(item, field):
        return series(item.get(field), hours, f"{item['iden']}.{field}")

    def shape(spec, rule):
        try:
            return profile_shape(spec, provenance, hours)
        except (OSError, TypeError, ValueError, EOFError) as error:
            fails.append(f'{rule} unverified: {error}')
            return None

    def scaled_demand(item, label):
        data = shape(item.get('profile', ''), f'{label}: demand profile, shortfall and balance')
        if data is not None:
            return data / data.sum() * item['total']
        return None

    source = None

    def capacity(group, item, field):
        nonlocal source
        capacity_value = item[f'c_{field}']
        low, high = item[f'l_{field}']
        label = f"{item['iden']}: capacity outside l_{field}"
        if capacity_value < -1e-9 or not low - 1e-9 <= capacity_value <= high + 1e-9:
            if source is None:
                try:
                    source = original_case(provenance)
                except (OSError, TypeError, ValueError):
                    source = {}
            original = next((entry for entry in source.get(group, ())
                             if entry['iden'] == item['iden']), {})
            fixed = original.get(f'c_{field}', -1)
            if not source:
                label += ' (fixed input unavailable)'
            need(fixed >= 0 and fixed == capacity_value, label)
        return capacity_value

    def shortfall(item, unmet, demand, label):
        low, high = item['l_ns']
        limit(low - unmet, np.maximum(low, np.abs(unmet)), f'{label}: unmet below l_ns lower bound')
        limit(unmet - high, np.maximum(high, np.abs(unmet)), f'{label}: unmet above l_ns upper bound')
        if demand is not None:
            limit(unmet - demand, demand, f'{label}: unmet above hourly demand')

    def balance(supply, requirement, surplus, label, scale):
        residual = supply - requirement
        limit(-residual, scale, f'{label} balance violated')
        limit(np.abs(residual - surplus), requirement.max(), f'reported {label} surplus differs')

    def inventory(state, initial, change, scale, label, name):
        prev = np.concatenate(([initial], state[:-1]))
        limit(np.abs(state - (prev + change)), scale, f'{label}: {name} transition')

    def closure(state, initial, scale, label):
        if closed is True:
            need(abs(state[-1] - initial) <= tolerance(scale), f'{label}: year not closed')

    def availability(item):
        data = shape(item.get('profile', ''), f"{item['iden']}: availability")
        if data is not None:
            return data / data.mean() * item['capacity_factor']
        return None

    sy = result['system']
    need(sy['accounting_ok'] is True, 'system.accounting_ok is false')
    cost = emissions = 0.0
    generation = zero.copy()
    heat_supply = {}
    for gen in result['generator']:
        name = gen['iden']
        cap = capacity('generator', gen, 'prod')
        output = hourly(gen, 'e_prod')
        limit(-output, cap, f'{name}: negative electricity output')
        generation += output
        cf = availability(gen)
        gross = output
        share = gen.get('steam_share', 1.0)
        valid_share = type(share) in (int, float) and 0 < share <= 1
        need(valid_share, f'{name}: steam_share outside (0, 1]')
        if gen['type'] == 'elec + ther':
            heat = hourly(gen, 'h_prod')
            a, b = gen['a'], gen['b']
            heat_supply[name] = heat
            limit(-heat, b * cap, f'{name}: negative heat output')
            limit(heat - b * cap, b * cap, f'{name}: h > b C')
            if cf is not None:
                limit(heat - b * cf * cap, cap, f'{name}: h > b cf C')
            gross = output + a * heat
            if valid_share:
                heat_per_throughput = share * b
                limit(heat - heat_per_throughput * gross, cap, f'{name}: steam extraction exceeds inlet flow',
                      tolerance_multiplier=heat_per_throughput)
        if cf is not None:
            limit(gross - cf * cap, cap, f'{name}: generator availability exceeded')
        limit(gross - cap, cap, f'{name}: generator nameplate exceeded')
        cost += cap * gen['fix_cost_prod'] + gross.sum() * gen['var_cost_prod']
        emissions += gross.sum() * gen['var_emis_prod']

    net_storage = zero.copy()
    for store in result['flex']:
        name = store['iden']
        cap = capacity('flex', store, 'strg')
        charge, discharge, state = (hourly(store, field) for field in ('e_char', 'e_disc', 'e_strg'))
        power = cap / store['hours_of_storage']
        limit(-charge, min(power, cap), f'{name}: negative charge')
        limit(-discharge, min(power, cap), f'{name}: negative discharge')
        limit(np.maximum(charge, discharge) - power, min(power, cap), f'{name}: power above capacity / duration')
        if not store.get('charge_allowed', True):
            limit(np.abs(charge), 0, f'{name}: charging prohibited')
        limit(store.get('soc_min', 0) * cap - state, cap, f'{name}: SOC below minimum')
        limit(state - store.get('soc_max', 1) * cap, cap, f'{name}: SOC above maximum')
        initial = store['soc_ini'] * cap
        closure(state, initial, cap, name)
        efficiency = math.sqrt(store['round_trip_efficiency'])
        inflow_total = store.get('inflow_total', 0)
        inflow = zero
        spill = zero
        if inflow_total > 0:
            spill = hourly(store, 'e_spil')
            limit(-spill, 0, f'{name}: negative spillage')
            data = shape(store.get('inflow_profile', ''), f'{name}: inflow profile and storage transition')
            inflow = None if data is None else data / data.sum() * inflow_total
        elif store.get('e_spil'):
            limit(np.abs(hourly(store, 'e_spil')), 0, f'{name}: spillage without inflow')
        if inflow is not None:
            change = inflow - spill + efficiency * charge - discharge / efficiency
            inventory(state, initial, change, cap, name, 'storage')
        net_storage += discharge - charge
        cost += cap * store['fix_cost_strg']

    electricity_use = zero.copy()
    deliveries = {}
    for process in result['p2x']:
        name = process['iden']
        cap = capacity('p2x', process, 'prod')
        store_cap = capacity('p2x', process, 'strg')
        output, delivery, state = (hourly(process, field) for field in ('x_prod', 'x_supp', 'x_strg'))
        deliveries[name] = delivery
        limit(-output, cap, f'{name}: negative production')
        limit(-delivery, 0, f'{name}: negative delivery')
        limit(-state, store_cap, f'{name}: negative inventory')
        limit(state - store_cap, store_cap, f'{name}: inventory above c_strg')
        cf = availability(process)
        if cf is not None:
            limit(output - cf * cap, cap, f'{name}: PtX availability exceeded')
        limit(output - cap, cap, f'{name}: PtX nameplate exceeded')
        initial = process['soc_ini'] * store_cap
        inventory(state, initial, output - delivery,
                  max(store_cap, delivery.max()), name, 'inventory')
        closure(state, initial, store_cap, name)
        electricity_use += process['pow_use_elec_prod'] * output
        if process['type'] == 'elec + ther':
            heat = sum((heat_supply[n] for n in process['supply_sources']), zero)
            balance(heat, process['pow_use_ther_prod'] * output,
                    hourly(process, 'heat_surplus'), f'{name}: heat', heat.max())
        cost += cap * process['fix_cost_prod'] + store_cap * process['fix_cost_strg'] \
            + output.sum() * process['var_cost_prod']

    electric = result['demand']['e']
    demand = scaled_demand(electric, 'electricity')
    unmet = hourly(electric, 'output_ns')
    shortfall(electric, unmet, demand, 'electricity')
    try:
        floor = effective_floor(provenance, hours)
    except (OSError, TypeError, ValueError) as error:
        fails.append(f'electricity: hourly coverage floor unverified: {error}')
        floor = None
    if floor is not None:
        if demand is None:
            fails.append('electricity: hourly coverage floor unverified: demand unavailable')
        else:
            limit(unmet - (1 - floor) * demand, demand, 'electricity: hourly coverage floor violated')
    if demand is not None:
        balance(generation + net_storage - electricity_use + unmet, demand,
                hourly(electric, 'surplus'), 'electricity', max(demand.max(), generation.max()))
    notes.append(f'unmet electricity {unmet.sum():.3g} MWh')

    for product in result['demand']['x']:
        if product['total'] <= 0:
            continue
        label = product['iden']
        demand = scaled_demand(product, label)
        shortage = hourly(product, 'output_ns')
        shortfall(product, shortage, demand, label)
        supply = sum((deliveries[n] for n in product['supply_sources']), zero)
        if demand is not None:
            balance(supply + shortage, demand, hourly(product, 'surplus'), f'{label}: product', demand.max())
        notes.append(f'unmet {label} {shortage.sum():.3g}')

    need(abs(cost - sy['cost']) <= 1e-9 * abs(cost) + 1e-6, f"system cost {sy['cost']} != recomputed {cost}")
    need(abs(emissions - sy['emis']) <= 1e-9 * abs(emissions) + 1e-6,
         f"emissions {sy['emis']} != recomputed {emissions}")
    need(abs(sy['allocated']['cost'] + sy['unallocated']['cost'] - cost) <= 1e-9 * abs(cost) + 1e-6,
         'cost does not reconcile')
    need(abs(sy['allocated']['emis'] + sy['unallocated']['emis'] - emissions) <= 1e-9 * abs(emissions) + 1e-6,
         'emissions do not reconcile')
    options = provenance['options']
    if 'carbon-constraint' in options:
        cap = options['carbon-constraint'] * electric['total']
        need(emissions <= cap + tolerance(max(abs(cap), abs(emissions))), 'carbon cap exceeded')
    if 'non-served-power-constraint' in options:
        cap = options['non-served-power-constraint'] * electric['total']
        need(unmet.sum() <= cap + tolerance(electric['total']), 'reliability cap exceeded')
    need(sy['checks']['objective_reconciliation']['ok'] is True, 'objective_reconciliation (IES Optimiser) failed')
    return cost, emissions


def main(paths):
    if not paths:
        print('usage: check_invariants.py RESULT.ies-optimiser.json [...]', file=sys.stderr)
        return 2
    bad = False
    for path in paths:
        fails, notes, cost, emissions = check(path)
        bad |= bool(fails)
        status = 'FAIL' if fails else 'PASS'
        totals = f'cost {cost:,.2f}  emis {emissions:,.2f}' if cost is not None else 'totals unavailable'
        print(f"{status}  {os.path.basename(path)}  {totals}  {'; '.join(notes)}")
        for failure in fails:
            print('      ' + failure)
    return int(bad)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
