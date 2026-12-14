"""Tests for the independent, derived storage reporting view."""

from copy import deepcopy
import importlib.util
import json
from math import nextafter, sqrt
from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / 'tools' / 'storage_flows.py'
SPEC = importlib.util.spec_from_file_location('storage_flows', SCRIPT)
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


def storage(name, eta, charge, discharge, states, *, capacity=20, charge_allowed=True, spill=()):
    return {
        'iden': name, 'round_trip_efficiency': eta, 'e_char': charge, 'e_disc': discharge,
        'e_strg': states, 'c_strg': capacity, 'hours_of_storage': 2, 'soc_ini': 0.5,
        'charge_allowed': charge_allowed, 'e_spil': list(spill),
    }


def saved_result(stores, surplus):
    return {
        'solver': {'stat_succ': 1, 'objective': 40},
        'system': {'accounting_ok': True, 'cost': 40, 'output': 42, 'emis': 20},
        'provenance': {'hours': len(surplus)},
        'demand': {'e': {'surplus': surplus, 'shadow_prices': {'demand_match': [11] * len(surplus)}}},
        'flex': stores,
    }


@pytest.mark.parametrize('eta, c, d, expected', [
    (0.81, 10, 8.1, (0, 0, 1.9)),
    (0.81, 10, 4.05, (5, 0, 0.95)),
    (0.81, 10, 12.15, (0, 4.05, 1.9)),
    (1, 10, 2, (8, 0, 0)),
    (1, 2, 10, (0, 8, 0)),
    (0.81, 0, 2, (0, 2, 0)),
    (0.81, 2, 0, (2, 0, 0)),
    (0.81, 0, 0, (0, 0, 0)),
    (0.81, 10, nextafter(8.1, 10), (0, 0, 1.9)),
])
def test_cycle_cancellation(eta, c, d, expected):
    new_c, new_d, avoided = tool.cancel_cycle(c, d, eta)
    assert (new_c, new_d, avoided) == pytest.approx(expected, abs=1e-12)
    assert min(new_c, new_d) == 0
    assert 0 <= new_c <= c and 0 <= new_d <= d
    assert sqrt(eta) * new_c - new_d / sqrt(eta) == pytest.approx(sqrt(eta) * c - d / sqrt(eta))
    assert new_d - new_c - (d - c) == pytest.approx(avoided)
    assert tool.cancel_cycle(new_c, new_d, eta) == (new_c, new_d, 0)


def test_one_hour_report_has_zero_adjusted_flows_and_1_9_more_surplus():
    doc = saved_result([storage('battery', 0.81, [10], [8.1], [10])], [2])
    report = tool.storage_flows(doc)
    store = report['stores'][0]
    assert store['adjusted']['charge_MWh'] == store['adjusted']['discharge_MWh'] == [0]
    assert report['raw_totals_MWh'] == pytest.approx({
        'charge': 10, 'discharge': 8.1, 'throughput': 18.1, 'conversion_losses': 1.9,
        'electricity_surplus': 2,
    })
    assert report['adjusted_totals_MWh'] == pytest.approx({
        'charge': 0, 'discharge': 0, 'throughput': 0, 'conversion_losses': 0,
        'electricity_surplus': 3.9,
    })
    assert report['electricity_surplus']['avoided_cycle_losses_MWh'] == pytest.approx([1.9])
    assert report['omitted'] == ['electricity-equivalent output', 'allocations', 'KPIs']


def test_hourly_balances_and_idempotence_with_multiple_stores_and_inflow():
    stores = [
        storage('battery', 0.81, [10, 0], [8.1, 0], [10, 10]),
        storage('pumped_hydro', 0.81, [4, 2], [1.62, 3.24], [12.8, 13.0], spill=[1, 1]),
        storage('unpumped_hydro', 1, [0, 0], [1, 2], [11, 9], charge_allowed=False, spill=[1, 0]),
        storage('zero_capacity', 0.81, [0, 0], [0, 0], [0, 0], capacity=0),
    ]
    inflow = [[0, 0], [2, 3], [3, 0], [0, 0]]
    doc = saved_result(stores, [0, 1])
    doc['generator'] = [{'iden': 'g', 'e_prod': [13, 14], 'var_emis_prod': 2}]
    original = deepcopy(doc)
    report = tool.storage_flows(doc)
    assert doc == original

    net = [0.0, 0.0]
    raw_net = [0.0, 0.0]
    reapply = deepcopy(doc)
    for store, view, water, rewritten in zip(stores, report['stores'], inflow, reapply['flex'], strict=True):
        capacity, root = store['c_strg'], sqrt(store['round_trip_efficiency'])
        rating = capacity / store['hours_of_storage']
        state = store['soc_ini'] * capacity
        adj_c = view['adjusted']['charge_MWh']
        adj_d = view['adjusted']['discharge_MWh']
        for hour, (c, d) in enumerate(zip(adj_c, adj_d, strict=True)):
            assert 0 <= c <= rating and 0 <= d <= rating and min(c, d) == 0
            if not store['charge_allowed']:
                assert c == 0
            spill = store['e_spil'][hour] if store['e_spil'] else 0
            expected = state + water[hour] - spill + root * c - d / root
            state = store['e_strg'][hour]
            assert state == pytest.approx(expected)
            net[hour] += d - c
            raw_net[hour] += store['e_disc'][hour] - store['e_char'][hour]
        rewritten.update(e_char=adj_c, e_disc=adj_d)
    surplus = report['electricity_surplus']
    assert surplus['adjusted_MWh'] == pytest.approx([adj - raw + s for adj, raw, s in
                                                      zip(net, raw_net, surplus['raw_MWh'], strict=True)])
    reapply['demand']['e']['surplus'] = surplus['adjusted_MWh']
    repeated = tool.storage_flows(reapply)
    assert repeated['adjusted_totals_MWh'] == report['adjusted_totals_MWh']
    assert repeated['electricity_surplus']['adjusted_MWh'] == surplus['adjusted_MWh']
    assert repeated['electricity_surplus']['avoided_cycle_losses_MWh'] == [0, 0]
    assert [row['adjusted'] for row in repeated['stores']] == [row['adjusted'] for row in report['stores']]


def test_negative_noise_records_only_the_net_surplus_correction():
    doc = saved_result([storage('battery', 0.81, [-1e-10, 2], [2, -1e-10], [10, 10])], [1, 1])
    report = tool.storage_flows(doc)
    surplus = report['electricity_surplus']
    assert report['stores'][0]['adjusted']['charge_MWh'] == [0, 2]
    assert report['stores'][0]['adjusted']['discharge_MWh'] == [2, 0]
    assert surplus['avoided_cycle_losses_MWh'] == [0, 0]
    assert surplus['negative_flow_roundoff_MWh'] == [-1e-10, 1e-10]
    assert surplus['adjusted_MWh'] == [1 - 1e-10, 1 + 1e-10]


@pytest.mark.parametrize('change, match', [
    ({'e_char': [-1]}, 'negative grid flow'),
    ({'e_disc': [float('nan')]}, 'finite hourly values'),
    ({'round_trip_efficiency': 0}, 'round-trip efficiency'),
    ({'e_char': []}, 'finite hourly values'),
])
def test_invalid_saved_flows_report_an_error(change, match):
    store = storage('battery', 0.81, [10], [8.1], [10])
    store.update(change)
    with pytest.raises(ValueError, match=match):
        tool.storage_flows(saved_result([store], [0]))


def test_cli_exposes_separate_json_view_for_no_storage(tmp_path):
    doc = saved_result([], [3])
    path = tmp_path / 'case.json'
    path.write_text(json.dumps(doc), encoding='utf-8')
    result = subprocess.run([sys.executable, str(SCRIPT), '--json', str(path)],
                            capture_output=True, text=True, check=True)
    [report] = json.loads(result.stdout)
    assert report['source'] == str(path)
    assert report['stores'] == []
    assert report['raw_totals_MWh'] == report['adjusted_totals_MWh']
    assert report['adjusted_totals_MWh']['electricity_surplus'] == 3
    assert json.loads(path.read_text(encoding='utf-8')) == doc
