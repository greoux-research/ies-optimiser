#!/usr/bin/env python3
"""Report direct costs of Power-to-X products from solved IES Optimiser results.

    tools/product_costs.py RESULT.ies-optimiser.json [RESULT ...]

Annual dedicated plant, store and variable costs are combined with hourly
energy valuation at the electricity and process heat balance duals. Shortage
penalties and the system-wide allocation KPI are reported separately.
"""

import json
import sys

import numpy as np


def energy_cost(use, balance, label, diagnostics):
    """Value use at its balance-row dual, or record why it is unavailable."""
    if not np.any(use):
        return 0.0
    dual = (balance.get('shadow_prices') or {}).get('demand_match')
    try:
        price = np.asarray(dual, dtype=float)
    except (TypeError, ValueError):
        price = None
    if price is None or price.shape != use.shape or not np.isfinite(price).all():
        diagnostics.append(f'{label}: demand_match must contain a finite dual for each hour')
        return None
    return float(np.dot(use, price))


def product_costs(doc):
    """Return one report per active product demand. Costs are in USD."""
    processes = {p['iden']: p for p in doc['p2x']}
    rows = []
    for d in doc['demand']['x']:
        requested = d['total']
        if requested <= 0:
            continue
        production = supply = plant_fixed = store_fixed = process_variable = 0.0
        electricity = []
        heat = []
        diagnostics = []
        for name in dict.fromkeys(d['supply_sources']):
            process = processes[name]
            output = np.asarray(process['x_prod'], dtype=float)
            gross = float(output.sum())
            production += gross
            supply += float(np.sum(process['x_supp']))
            plant_fixed += process['c_prod'] * process['fix_cost_prod']
            store_fixed += process['c_strg'] * process['fix_cost_strg']
            process_variable += process['var_cost_prod'] * gross
            electricity.append(energy_cost(
                output * process['pow_use_elec_prod'], doc['demand']['e'],
                f'{name} electricity', diagnostics,
            ))
            if process['type'] == 'elec + ther':
                heat.append(energy_cost(
                    output * process['pow_use_ther_prod'], process,
                    f'{name} heat', diagnostics,
                ))

        unmet = float(np.sum(d['output_ns']))
        delivered = max(0.0, requested - unmet)
        inventory_draw = supply - production
        warnings = []
        if inventory_draw > max(1e-6, 1e-9 * supply):
            warnings.append('Net inventory draw: annual production costs and delivered units cover different volumes.')
        electricity_cost = None if None in electricity else sum(electricity)
        heat_cost = None if None in heat else sum(heat)
        plant_cost = plant_fixed + store_fixed + process_variable
        direct_cost = None if diagnostics else plant_cost + electricity_cost + heat_cost

        rows.append({
            'product': d['iden'],
            'demand': requested,
            'unmet': unmet,
            'production': production,
            'delivered': delivered,
            'surplus': supply - delivered,
            'net_inventory_draw': inventory_draw,
            'annual_cost_usd': {
                'plant_fixed': plant_fixed,
                'store_fixed': store_fixed,
                'process_variable': process_variable,
                'electricity': electricity_cost,
                'heat': heat_cost,
                'direct': direct_cost,
                'shortage_penalty': unmet * d['var_cost_ns'],
            },
            'per_delivered_unit': direct_cost / delivered if direct_cost is not None and delivered else None,
            'per_produced_unit': direct_cost / production if direct_cost is not None and production else None,
            # The original keys still divide by requested demand.
            'plant': plant_cost / requested,
            'electricity': electricity_cost / requested if electricity_cost is not None else None,
            'heat': heat_cost / requested if heat_cost is not None else None,
            'direct': direct_cost / requested if direct_cost is not None else None,
            'allocation_kpi': d['kpis']['cost'],
            'diagnostics': diagnostics,
            'warnings': warnings,
        })
    return rows


def display(value):
    return 'unavailable' if value is None else f'{value:,.9g}'


def main(paths):
    for path in paths:
        with open(path, encoding='utf-8') as f:
            doc = json.load(f)
        for row in product_costs(doc):
            print(f"{path}  {row['product']}")
            print(
                f"  Annual quantities: demand {display(row['demand'])}, unmet {display(row['unmet'])}, "
                f"produced {display(row['production'])}, delivered {display(row['delivered'])}, "
                f"surplus {display(row['surplus'])}, net inventory draw {display(row['net_inventory_draw'])}"
            )
            costs = row['annual_cost_usd']
            print(
                f"  Annual USD: fixed plant {display(costs['plant_fixed'])}, fixed store {display(costs['store_fixed'])}, "
                f"process variable {display(costs['process_variable'])}, electricity {display(costs['electricity'])}, "
                f"heat {display(costs['heat'])}, direct total {display(costs['direct'])}"
            )
            print(f"  Annual shortage penalty (separate, USD): {display(costs['shortage_penalty'])}")
            print(
                f"  Direct USD per delivered unit: {display(row['per_delivered_unit'])}; "
                f"per produced unit: {display(row['per_produced_unit'])}; "
                f"per requested unit: {display(row['direct'])}"
            )
            print(f"  Allocation KPI (per requested unit): {display(row['allocation_kpi'])}")
            for diagnostic in row['diagnostics']:
                print(f'  Unavailable valuation: {diagnostic}')
            for warning in row['warnings']:
                print(f'  Warning: {warning}')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
