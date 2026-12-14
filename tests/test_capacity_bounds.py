"""Capacity bounds govern what is built, not how it is operated.

l_prod and l_strg bound installed capacity. They were also applied to the
hourly variables, so a minimum capacity became a minimum output, inventory,
charge and discharge in every hour, an energy bound was applied to power
variables, and product delivery inherited the production plant's bound.
"""

import numpy as np
import pytest

from ies_optimiser import fcn as u
from conftest import demand_x, flex, generator, p2x, solve, system


def test_minimum_capacity_does_not_force_output(horizon):
    hours = horizon(24)
    s = system(
        generators=[
            generator('must_build', fix=1.0, var=1000.0, l_prod=(50, 100)),
            generator('cheap', fix=1.0, var=1.0),
        ],
        e_total=10.0 * hours)
    ok, s = solve(s)
    assert ok

    built = [g for g in s['generator'] if g['iden'] == 'must_build'][0]
    assert built['c_prod'] >= 50.0                      # the minimum is still installed
    assert sum(built['e_prod']) == pytest.approx(0.0)   # but it need not run


def test_minimum_storage_capacity_does_not_force_inventory_or_cycling(horizon):
    hours = horizon(24)
    s = system(
        generators=[generator('cheap', fix=1.0, var=1.0)],
        flexes=[flex('bstr', fix=1.0, l_strg=(10, 100), soc_ini=0.0)],
        e_total=10.0 * hours)
    ok, s = solve(s)
    assert ok

    f = s['flex'][0]
    assert f['c_strg'] >= 10.0
    assert sum(f['e_char']) == pytest.approx(0.0)
    assert sum(f['e_disc']) == pytest.approx(0.0)
    assert min(f['e_strg']) == pytest.approx(0.0)       # the store may sit empty


def test_charge_and_discharge_are_limited_by_duration_not_energy_bounds(horizon):
    """Power is bounded by c_strg / hours_of_storage, an MW quantity."""
    hours = horizon(24)
    shape = [1.0] * 12 + [0.0] * 12          # surplus first: the store begins empty
    s = system(
        generators=[generator('solar', fix=1.0, var=0.0, profile=shape, cf=0.5),
                    generator('peaker', fix=1.0, var=500.0)],
        flexes=[flex('bstr', fix=1.0, hours=4, l_strg=(0, 1e6), soc_ini=0.0)],
        e_total=100.0 * hours)
    ok, s = solve(s)
    assert ok

    f = s['flex'][0]
    limit = f['c_strg'] / 4
    assert max(f['e_char']) <= limit + 1e-6
    assert max(f['e_disc']) <= limit + 1e-6
    assert max(f['e_disc']) > 0


def test_delivery_may_exceed_the_production_rate_from_storage(horizon):
    """A store exists so delivery need not track production."""
    hours = horizon(24)
    spike = [0.0] * (hours - 1) + [1.0]
    s = system(
        generators=[generator('cheap', fix=1.0, var=1.0)],
        p2xs=[p2x('ro', elec_use=0.001, fix_prod=1.0, fix_strg=0.01,
                  l_prod=(0, 15), l_strg=(0, 1e6), soc_ini=0.0)],
        e_total=10.0 * hours,
        xs=[demand_x('water', 240.0, ['ro'], profile=spike)])
    ok, s = solve(s)
    assert ok

    ro = s['p2x'][0]
    water = [d for d in s['demand']['x'] if d['iden'] == 'water'][0]
    assert sum(water['output_ns']) == pytest.approx(0.0)     # fully served
    assert ro['c_prod'] <= 15.0 + 1e-9                       # capacity honours its bound
    assert max(ro['x_supp']) == pytest.approx(240.0)         # delivery far exceeds it
    assert max(ro['x_supp']) > ro['c_prod']


def test_output_is_held_to_nameplate_when_the_profile_exceeds_one(horizon):
    """capacity_factor above the profile's own mean/max scales it past one."""
    hours = horizon(24)
    shape = [1.0] * 12 + [0.5] * 12                   # mean/max = 0.75
    assert max(u.cf_h(shape, 0.9, hours=hours)) == pytest.approx(1.2)

    s = system(generators=[generator('vre', fix=1.0, var=0.0, profile=shape,
                                     cf=0.9, c_prod=100)],
               e_total=1000.0 * hours)
    ok, s = solve(s)
    assert ok

    g = s['generator'][0]
    assert max(g['e_prod']) == pytest.approx(100.0)   # not 120
    assert max(g['e_prod']) <= g['c_prod'] + 1e-9


def test_cogeneration_nameplate_uses_the_electrical_capacity(horizon, monkeypatch):
    """e + a*h <= c_prod and h <= b*c_prod. Never h <= c_prod: b exceeds one."""
    hours = horizon(24)
    a, b = 0.25, 1.5
    monkeypatch.setattr(u, 'thermo', lambda *args, **kwargs: (a, b, False))

    shape = [1.0] * 12 + [0.5] * 12
    s = system(
        generators=[generator('chp', fix=1.0, var=1.0, kind='elec + ther',
                              profile=shape, cf=0.9, c_prod=100,
                              turbine=(564, 152), cond=0.05)],
        p2xs=[p2x('med', elec_use=0.001, ther_use=1.0, kind='elec + ther',
                  sources=('chp',), temperature=80, fix_prod=1.0, fix_strg=0.01)],
        e_total=10.0 * hours,
        xs=[demand_x('water', 3000.0, ['med'])])
    ok, s = solve(s)
    assert ok

    g = s['generator'][0]
    for e, h in zip(g['e_prod'], g['h_prod']):
        assert e + a * h <= g['c_prod'] + 1e-6
        assert h <= b * g['c_prod'] + 1e-6
    assert max(g['h_prod']) > g['c_prod']             # heat legitimately exceeds it


def _capacity_report(case, result):
    import json
    from tools.capacity_bounds import capacity_bounds

    return capacity_bounds(json.dumps(case).encode(), result.document)


def test_capacity_report_matches_an_independent_upper_bound_perturbation():
    from copy import deepcopy
    from ies_optimiser import RunConfig, solve

    # For 0 < U < 2 the capped generator costs 25 U and the backup 100 (2-U).
    cfg = RunConfig(hours=1)
    case = system(generators=[generator('limited', fix=5, var=20, l_prod=(0, 1)),
                              generator('backup', c_prod=10, var=100)],
                  e_total=2, e_kwargs={'l_ns': (0, 0)})
    baseline = solve(case, config=cfg)
    assert baseline.optimal and baseline.accounting_ok
    assert baseline.objective == pytest.approx(125)
    [limited, fixed] = _capacity_report(case, baseline)
    assert limited['active_side'] == 'upper'
    assert limited['headroom'] == pytest.approx(0)
    assert limited['raw_reduced_cost'] == pytest.approx(-75)
    assert limited['upper_relaxation_local_benefit'] == pytest.approx(75)
    assert limited['reduced_cost_unit'] == 'USD/MW'

    modified = deepcopy(case)
    modified['generator'][0]['l_prod'][1] += 0.01
    relaxed = solve(modified, config=cfg)
    assert relaxed.optimal and relaxed.accounting_ok
    assert relaxed.objective == pytest.approx(124.25)
    assert (baseline.objective - relaxed.objective) / 0.01 == pytest.approx(
        limited['upper_relaxation_local_benefit'],
    )
    assert case['generator'][0]['l_prod'][1] == 1
    assert fixed['mode'] == fixed['active_side'] == 'fixed'
    assert fixed['raw_reduced_cost'] is fixed['headroom'] is fixed['upper_relaxation_local_benefit'] is None
    assert 'c_prod_reduced_cost' not in baseline.document['generator'][1]


def test_capacity_report_distinguishes_lower_slack_and_coincident_bounds():
    from ies_optimiser import RunConfig, solve

    case = system(generators=[generator('slack', fix=5, var=20, l_prod=(0, 10)),
                              generator('lower', fix=10, var=100, l_prod=(1, 5)),
                              generator('coincident', fix=1, var=120, l_prod=(1, 1))],
                  e_total=2, e_kwargs={'l_ns': (0, 0)})
    result = solve(case, config=RunConfig(hours=1))
    assert result.optimal and result.accounting_ok
    slack, lower, coincident = _capacity_report(case, result)
    assert slack['active_side'] == 'slack' and slack['headroom'] == pytest.approx(8)
    assert slack['raw_reduced_cost'] == pytest.approx(0)
    assert lower['active_side'] == 'lower' and lower['raw_reduced_cost'] == pytest.approx(10)
    assert lower['upper_relaxation_local_benefit'] is None
    assert coincident['active_side'] == 'coincident' and coincident['valuation'] == 'ambiguous'
    assert coincident['upper_relaxation_local_benefit'] is None


def test_binding_zero_reduced_cost_and_absent_historical_value_are_distinct():
    from ies_optimiser import RunConfig, solve

    case = system(generators=[generator('free', l_prod=(0, 1))],
                  e_total=1, e_kwargs={'l_ns': (0, 0)})
    result = solve(case, config=RunConfig(hours=1))
    assert result.optimal and result.accounting_ok
    [zero] = _capacity_report(case, result)
    assert zero['active_side'] == 'upper'
    assert zero['valuation'] == 'available'
    assert zero['raw_reduced_cost'] == zero['upper_relaxation_local_benefit'] == 0
    result.document['generator'][0].pop('c_prod_reduced_cost')
    [older] = _capacity_report(case, result)
    assert older['active_side'] == 'upper'
    assert older['valuation'] == 'unavailable'
    assert older['raw_reduced_cost'] is older['upper_relaxation_local_benefit'] is None


def test_capacity_report_uses_local_scale_for_each_bound():
    from tools.capacity_bounds import bound_side

    assert bound_side(1e-6, 0, 1e9) == 'lower'
    assert bound_side(1, 0, 1e9) == 'slack'
    assert bound_side(1e9 - 0.1, 0, 1e9) == 'upper'
    assert bound_side(0.000002, 0, 0.000004) == 'both'


def test_capacity_report_refuses_an_unrelated_original_case():
    import json
    from ies_optimiser import RunConfig, solve
    from tools.capacity_bounds import capacity_bounds

    case = system(generators=[generator('g', fix=1, l_prod=(0, 5))], e_total=2)
    result = solve(case, config=RunConfig(hours=1))
    case['generator'][0]['l_prod'][1] = 6
    with pytest.raises(ValueError, match='does not match the recorded input digest'):
        capacity_bounds(json.dumps(case).encode(), result.document)
