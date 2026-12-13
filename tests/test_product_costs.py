"""Direct product costing from saved optimisation results."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

from conftest import demand_x, generator, p2x, solve, system
from ies_optimiser import fcn

SCRIPT = Path(__file__).resolve().parents[1] / 'tools' / 'product_costs.py'
SPEC = importlib.util.spec_from_file_location('product_costs', SCRIPT)
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


@pytest.fixture
def shortage(horizon):
    horizon(1)

    def result(limit):
        ok, doc = solve(system(
            generators=[generator('g', var=100, c_prod=10)],
            p2xs=[p2x('process', elec_use=1, c_prod=limit, c_strg=0)],
            e_total=1, e_kwargs={'var_cost_ns': 10},
            xs=[demand_x('water', 1, ['process'], var_cost_ns=500)],
        ))
        assert ok
        return doc

    return result


@pytest.mark.parametrize('limit, production, input_cost, unit_cost', [
    (2, 1, 100, 100),
    (0.5, 0.5, 50, 100),
    (0, 0, 0, None),
])
def test_shortage_uses_balance_dual_at_fixed_shortfall_bounds(shortage, limit, production, input_cost, unit_cost):
    doc = shortage(limit)
    prices = doc['demand']['e']['shadow_prices']
    assert prices['demand_match'] == [100]
    assert prices['demand_marginal'] == [10]
    [row] = tool.product_costs(doc)
    assert row['demand'] == 1
    assert row['production'] == row['delivered'] == production
    assert row['unmet'] == 1 - production
    assert row['surplus'] == 0
    assert row['annual_cost_usd']['electricity'] == row['annual_cost_usd']['direct'] == input_cost
    assert row['annual_cost_usd']['shortage_penalty'] == 500 * (1 - production)
    assert row['per_delivered_unit'] == row['per_produced_unit'] == unit_cost
    assert row['direct'] == input_cost  # compatibility denominator is requested demand


def test_costs_of_two_suppliers_are_added_once(horizon):
    horizon(1)
    ok, doc = solve(system(
        generators=[generator('g', var=100, c_prod=10)],
        p2xs=[p2x('first', elec_use=1, c_prod=1, c_strg=2, fix_prod=4, fix_strg=5, var_prod=3),
              p2x('second', elec_use=1, c_prod=2, c_strg=3, fix_prod=6, fix_strg=7, var_prod=4)],
        e_total=1,
        xs=[demand_x('water', 2, ['first', 'second'])],
    ))
    assert ok
    before = json.dumps(doc)
    [row] = tool.product_costs(doc)
    assert json.dumps(doc) == before
    assert row['production'] == row['delivered'] == 2
    assert row['annual_cost_usd'] == pytest.approx({
        'plant_fixed': 16, 'store_fixed': 31, 'process_variable': 7,
        'electricity': 200, 'heat': 0, 'direct': 254, 'shortage_penalty': 0,
    })
    assert row['per_delivered_unit'] == row['per_produced_unit'] == pytest.approx(127)


def test_surplus_distinguishes_produced_and_delivered(shortage):
    doc = shortage(2)
    # A saved dispatch with flat inventory and one surplus unit.
    doc['p2x'][0].update(x_prod=[2], x_supp=[2])
    doc['demand']['x'][0]['surplus'] = [1]
    [row] = tool.product_costs(doc)
    assert row['production'] == 2
    assert row['delivered'] == row['surplus'] == 1
    assert row['per_delivered_unit'] == 200
    assert row['per_produced_unit'] == 100
    assert not row['warnings']


def test_legacy_inventory_draw_warns_when_total_delivery_exceeds_production(shortage):
    doc = shortage(0)
    doc['p2x'][0].update(c_strg=1, soc_ini=1, x_strg=[0], x_supp=[1], fix_cost_strg=5)
    doc['demand']['x'][0]['output_ns'] = [0]
    [row] = tool.product_costs(doc)
    assert row['production'] == 0
    assert row['delivered'] == row['net_inventory_draw'] == 1
    assert row['per_produced_unit'] is None
    assert row['per_delivered_unit'] == 5
    assert 'Net inventory draw' in row['warnings'][0]


@pytest.fixture
def heat_scarcity(horizon, monkeypatch):
    horizon(1)
    monkeypatch.setattr(fcn, 'thermo', lambda *args, **kwargs: (0.25, 1.5, False))
    ok, doc = solve(system(
        generators=[generator('chp', kind='elec + ther', c_prod=1, turbine=(564, 152), cond=0.05)],
        p2xs=[p2x('med', elec_use=0, kind='elec + ther', ther_use=2, sources=('chp',),
                 temperature=80, c_prod=2, c_strg=0)],
        e_total=0.5,
        xs=[demand_x('water', 1, ['med'], var_cost_ns=500)],
    ))
    assert ok
    return doc


def test_heat_scarcity_uses_the_process_dual_once(heat_scarcity):
    process = heat_scarcity['p2x'][0]
    assert process['x_prod'] == pytest.approx([0.75])
    assert process['shadow_prices']['demand_match'] == pytest.approx([250])
    assert heat_scarcity['demand']['e']['shadow_prices']['demand_match'] == pytest.approx([0])
    # The report uses the process requirement. Changing the gross heat field in
    # a copy of the result must not change its valuation.
    heat_scarcity['generator'][0]['h_prod'] = [3]
    [row] = tool.product_costs(heat_scarcity)
    assert row['annual_cost_usd']['heat'] == pytest.approx(375)
    assert row['annual_cost_usd']['shortage_penalty'] == pytest.approx(125)
    assert row['per_delivered_unit'] == row['per_produced_unit'] == pytest.approx(500)


@pytest.mark.parametrize('bad_dual', [None, [], [0, 250], [float('nan')], [float('inf')], ['invalid']])
def test_unavailable_heat_dual_does_not_zero_price(heat_scarcity, bad_dual):
    heat_scarcity['p2x'][0]['shadow_prices']['demand_match'] = bad_dual
    [row] = tool.product_costs(heat_scarcity)
    assert row['annual_cost_usd']['heat'] is None
    assert row['annual_cost_usd']['electricity'] == 0
    assert row['annual_cost_usd']['direct'] is None
    assert row['heat'] is row['direct'] is row['per_delivered_unit'] is row['per_produced_unit'] is None
    assert 'med heat: demand_match' in row['diagnostics'][0]


def test_missing_electricity_dual_has_no_marginal_fallback(shortage):
    doc = shortage(0.5)
    del doc['demand']['e']['shadow_prices']['demand_match']
    [row] = tool.product_costs(doc)
    assert row['annual_cost_usd']['electricity'] is None
    assert row['diagnostics'] == ['process electricity: demand_match must contain a finite dual for each hour']


def test_cli_labels_denominators_and_unavailable_value(tmp_path, shortage):
    path = tmp_path / 'case.json'
    path.write_text(json.dumps(shortage(0)), encoding='utf-8')
    result = subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True, check=True)
    assert 'per delivered unit: unavailable' in result.stdout
    assert 'per produced unit: unavailable' in result.stdout
    assert 'per requested unit: 0' in result.stdout
    assert 'Annual shortage penalty (separate, USD): 500' in result.stdout
