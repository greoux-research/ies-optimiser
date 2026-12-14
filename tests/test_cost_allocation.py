"""Verify the standalone allocation report against solved, hand-checkable cases."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

from conftest import demand_x, generator, p2x, solve, system

SCRIPT = Path(__file__).resolve().parents[1] / 'tools' / 'cost_allocation.py'
SPEC = importlib.util.spec_from_file_location('cost_allocation', SCRIPT)
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


@pytest.fixture
def report_case(horizon):
    horizon(1)

    def report(generators, processes, electricity, products, e_kwargs=None):
        ok, doc = solve(system(generators=generators, p2xs=processes, e_total=electricity,
                               xs=products, e_kwargs=e_kwargs))
        assert ok and doc['system']['accounting_ok']
        before = json.dumps(doc)
        result = tool.cost_allocation(doc)
        assert json.dumps(doc) == before
        assert result['allocated_resource_cost'] + result['unallocated']['resource_cost'] == pytest.approx(
            doc['system']['cost'], abs=1e-9,
        )
        assert result['legacy_allocated_resource_cost'] == doc['system']['allocated']['cost']
        assert result['unallocated']['legacy_emissions'] == doc['system']['unallocated']['emis']
        for view, demand in zip([result['electricity'], *result['products']],
                                [doc['demand']['e'], *doc['demand']['x']], strict=True):
            assert view['legacy_cost_kpi'] == demand['kpis']['cost']
            assert view['legacy_resource_cost'] == demand.get('accounts', {}).get('resource_cost')
            assert view['legacy_emissions'] == demand.get('accounts', {}).get('emissions')
        return result, doc

    return report


@pytest.fixture
def hand_case(report_case):
    return report_case(
        [generator('g', var=10, emis=2, c_prod=10)],
        [p2x('ro', elec_use=1, c_prod=1, fix_prod=20, c_strg=1, fix_strg=15, var_prod=5)],
        9, [demand_x('water', 1, ['ro'])],
    )


def test_dedicated_cost_leaves_the_shared_pool(hand_case):
    view, _ = hand_case
    water = view['products'][0]
    assert view['system_resource_cost'] == 140
    assert view['shared_pool'] == 100
    assert view['dedicated_pool'] == 40
    assert view['electricity']['allocation_share'] == 0.9
    assert water['allocation_share'] == 0.1
    assert view['electricity']['legacy_resource_cost'] == 126
    assert water['legacy_resource_cost'] == 14
    assert view['electricity']['resource_cost'] == 90
    assert water['resource_cost'] == 50
    assert view['processes']['ro'] == {
        'owner': 'water', 'fixed_plant': 20, 'fixed_storage': 15, 'variable': 5, 'resource_cost': 40,
    }


def test_undefined_shares_preserve_owned_fixed_cost_and_leave_rest_unallocated(report_case):
    view, doc = report_case(
        [generator('g', var=1000, fix=5, c_prod=1)],
        [p2x('owned', elec_use=1, c_prod=1, fix_prod=20, c_strg=1, fix_strg=15),
         p2x('orphan', elec_use=1, c_prod=1, fix_prod=7, c_strg=0)],
        1, [demand_x('water', 1, ['owned'], var_cost_ns=50)],
        {'var_cost_ns': 10},
    )
    assert doc['system']['allocation_defined'] is False
    assert view['electricity']['resource_cost'] == 0
    assert view['products'][0]['legacy_resource_cost'] is None
    assert view['products'][0]['resource_cost'] == 35
    assert view['products'][0]['shortage_penalty'] == 50
    assert view['unallocated']['allocation_share'] is None
    assert view['unallocated']['shared'] == 5
    assert view['unallocated']['dedicated'] == 7
    assert view['unallocated']['resource_cost'] == 12
    assert view['shortage_penalty'] == 60
    assert view['system_resource_cost'] == 47


def test_inactive_demand_does_not_claim_unowned_process(report_case):
    view, doc = report_case(
        [generator('g', var=10, c_prod=2)],
        [p2x('orphan', elec_use=1, c_prod=1, c_strg=0, var_prod=-30)],
        0, [demand_x('water', 0, ['orphan'])],
    )
    assert doc['system']['allocation_defined'] is True
    assert view['electricity']['active'] is False
    assert view['products'][0]['active'] is False
    assert view['products'][0]['resource_cost'] == 0
    assert view['processes']['orphan']['owner'] is None
    assert view['unallocated']['allocation_share'] == 1
    assert view['unallocated']['shared'] == 10
    assert view['unallocated']['dedicated'] == -30
    assert view['unallocated']['resource_cost'] == -20


def test_multiple_products_and_two_suppliers_each_keep_their_own_costs(report_case):
    view, _ = report_case(
        [generator('g', var=10, c_prod=4)],
        [p2x('a', elec_use=1, c_prod=0.5, c_strg=0, fix_prod=8),
         p2x('b', elec_use=1, c_prod=0.5, c_strg=0, fix_prod=12),
         p2x('c', elec_use=1, c_prod=1, c_strg=0, fix_prod=20)],
        1, [demand_x('water', 1, ['a', 'b']), demand_x('hydrogen', 1, ['c']),
            demand_x('heat', 0, ['a'])],
    )
    water, hydrogen, heat = view['products']
    assert view['electricity']['resource_cost'] == pytest.approx(10)
    assert water['dedicated'] == 10 and water['resource_cost'] == pytest.approx(20)
    assert hydrogen['dedicated'] == 20 and hydrogen['resource_cost'] == pytest.approx(30)
    assert not heat['active'] and heat['dedicated'] == 0
    assert view['unallocated']['resource_cost'] == pytest.approx(0)


def test_unused_output_keeps_its_share_of_a_negative_shared_pool(report_case):
    view, _ = report_case(
        [generator('g', var=-10, c_prod=1)],
        [p2x('ro', elec_use=0.25, c_prod=1, c_strg=0, fix_prod=40)],
        0.5, [demand_x('water', 1, ['ro'])],
    )
    assert view['shared_pool'] == -10
    assert view['electricity']['resource_cost'] == -5
    assert view['products'][0]['resource_cost'] == 37.5
    assert view['unallocated']['allocation_share'] == 0.25
    assert view['unallocated']['shared'] == -2.5


def test_owned_product_surplus_stays_in_its_share(report_case):
    view, doc = report_case(
        [generator('g', var=10, c_prod=3)],
        [p2x('ro', elec_use=0.5, c_prod=3, c_strg=0, var_prod=-10)],
        1, [demand_x('water', 1, ['ro'])],
    )
    assert doc['demand']['x'][0]['surplus'] == pytest.approx([2])
    water = view['products'][0]
    assert water['allocation_share'] == pytest.approx(1.5 / 2.5)
    assert water['dedicated'] == -30
    assert water['shared'] == pytest.approx(15)
    assert water['resource_cost'] == pytest.approx(-15)
    assert view['unallocated']['resource_cost'] == pytest.approx(0)


def test_double_ownership_is_rejected(hand_case):
    _, doc = hand_case
    doc['demand']['x'][0]['supply_sources'].append('ro')
    with pytest.raises(ValueError, match='referenced more than once'):
        tool.cost_allocation(doc)


def test_inactive_null_accounts_are_unavailable(hand_case):
    _, doc = hand_case
    inactive = next(product for product in doc['demand']['x'] if not product['total'])
    inactive['accounts'] = None
    row = next(item for item in tool.cost_allocation(doc)['products'] if item['demand'] == inactive['iden'])
    assert row['legacy_resource_cost'] is None
    assert row['allocation_share'] is None
    assert row['resource_cost'] == 0


def test_costs_must_reconcile(hand_case):
    _, doc = hand_case
    doc['system']['unallocated']['share'] = 1
    with pytest.raises(ValueError, match='do not reconcile'):
        tool.cost_allocation(doc)


def test_cli_shows_both_views(tmp_path, hand_case):
    _, doc = hand_case
    path = tmp_path / 'case.json'
    path.write_text(json.dumps(doc), encoding='utf-8')
    result = subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True, check=True)
    table = [line.split() for line in result.stdout.splitlines()]
    assert table[2] == ['electricity', '126.00', '0.00', '90.00', '90.00', '0.00']
    assert table[3] == ['water', '14.00', '40.00', '10.00', '50.00', '0.00']
