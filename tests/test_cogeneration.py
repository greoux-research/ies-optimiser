"""Extraction limits for a turbine with hand-checkable thermodynamics."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path

import pytest

from conftest import demand_x, generator, p2x, system
from ies_optimiser import RunConfig, solve
from ies_optimiser import fcn, opt


@pytest.fixture
def fixed_thermo(monkeypatch):
    monkeypatch.setattr(fcn, 'thermo', lambda *args, **kwargs: (0.1, 2.0, False))


def turbine(**settings):
    return generator('turbine', c_prod=100, var=3, kind='elec + ther',
                     turbine=(290, 70), cond=0.05, **settings)


def plant(heat, *, factors=1, profile='', heat_profile='', electricity=0):
    return system(
        generators=[turbine(cf=factors, profile=profile)],
        p2xs=[p2x('process', elec_use=0, c_prod=300, c_strg=0, kind='elec + ther',
                  ther_use=1, sources=['turbine'], temperature=80)],
        xs=[demand_x('water', heat, ['process'], profile=heat_profile, l_ns=(0, 0))],
        e_total=electricity, e_kwargs={'l_ns': (0, 0)})


def assert_operating_point(result, electric, heat):
    assert result.optimal and result.accounting_ok
    unit, = result.document['generator']
    assert unit['e_prod'] == pytest.approx(electric)
    assert unit['h_prod'] == pytest.approx(heat)
    assert result.objective == pytest.approx(3 * (sum(electric) + 0.1 * sum(heat)))


@pytest.mark.parametrize(('heat', 'electric'), [(100, 40), (200, 80)])
def test_minimum_electricity_at_partial_and_full_extraction(fixed_thermo, heat, electric):
    result = solve(plant(heat), config=RunConfig(hours=1))
    assert_operating_point(result, [electric], [heat])
    assert result.document['demand']['e']['surplus'] == pytest.approx([electric])


def test_positive_heat_is_infeasible_at_zero_actual_power(fixed_thermo, monkeypatch):
    real_run = opt.run

    def pin_actual_power(solver, case, opts, stat):
        solver.Add(case['generator'][0]['e_prod'][0] == 0)
        return real_run(solver, case, opts, stat)

    monkeypatch.setattr(opt, 'run', pin_actual_power)
    result = solve(plant(100), config=RunConfig(hours=1))
    assert result.status == 'infeasible' and not result.optimal


@pytest.mark.parametrize(('factor', 'at_limit', 'electric'), [(0.0, 0, 0), (0.5, 100, 40)])
def test_zero_and_fractional_availability(fixed_thermo, factor, at_limit, electric):
    cfg = RunConfig(hours=1)
    result = solve(plant(at_limit, factors=factor), config=cfg)
    assert_operating_point(result, [electric], [at_limit])
    assert solve(plant(at_limit + 1, factors=factor), config=cfg).status == 'infeasible'


def test_availability_above_one_still_stops_at_nameplate(fixed_thermo):
    cfg = RunConfig(hours=2)

    def case(heat):
        return plant(heat, profile=[2, 0], heat_profile=[1, 0])

    result = solve(case(200), config=cfg)
    assert result.document['generator'][0]['availability']['profile_peak'] == pytest.approx(2)
    assert_operating_point(result, [80, 0], [200, 0])
    assert solve(case(201), config=cfg).status == 'infeasible'


def test_electric_operation_at_zero_heat(fixed_thermo):
    result = solve(plant(0, electricity=100), config=RunConfig(hours=1))
    assert_operating_point(result, [100], [0])


def test_unconnected_turbine_uses_electric_envelope(monkeypatch):
    def unexpected(*_args, **_kwargs):
        pytest.fail('A turbine without a heat consumer must not use thermodynamics')

    monkeypatch.setattr(fcn, 'thermo', unexpected)
    case = system(generators=[turbine(cf=0.5)], e_total=50, e_kwargs={'l_ns': (0, 0)})
    result = solve(case, config=RunConfig(hours=1))
    assert result.optimal and result.accounting_ok and result.objective == pytest.approx(150)
    unit, = result.document['generator']
    assert unit['type'] == 'elec' and unit['e_prod'] == pytest.approx([50])
    assert unit['h_prod'] == [] and unit['a'] == unit['b'] == 0
    assert result.document['solver']['stat_cons'] == 2  # electricity availability and balance


def test_independent_checker_catches_extraction_below_minimum(fixed_thermo, tmp_path):
    script = Path(__file__).resolve().parents[1] / 'tools' / 'check_invariants.py'
    spec = importlib.util.spec_from_file_location('independent_checker', script)
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    result = solve(plant(100), config=RunConfig(hours=1))
    assert_operating_point(result, [40], [100])
    output = tmp_path / 'result.json'
    output.write_text(json.dumps(result.document))
    assert checker.check(output)[0] == []
    corrupted = deepcopy(result.document)
    corrupted['generator'][0]['e_prod'][0] = 39
    assert corrupted['system']['accounting_ok']
    output.write_text(json.dumps(corrupted))
    failures = checker.check(output)[0]
    assert 'turbine: steam extraction exceeds inlet flow (hour 0)' in failures
    assert not any('availability exceeded' in message or 'nameplate exceeded' in message for message in failures)


def with_share(case, share):
    case['generator'][0]['steam_share'] = share
    return case


@pytest.mark.parametrize('engine', ['GLOP', 'CLP'])
def test_half_steam_share_reaches_its_own_nameplate(fixed_thermo, engine):
    cfg = RunConfig(hours=1, solver=engine)
    result = solve(with_share(plant(100), 0.5), config=cfg)
    assert_operating_point(result, [90], [100])
    unit, = result.document['generator']
    assert (unit['steam_share'], unit['a'], unit['b']) == (0.5, 0.1, 2.0)
    assert solve(with_share(plant(101), 0.5), config=cfg).status == 'infeasible'


@pytest.mark.parametrize('engine', ['GLOP', 'CLP'])
def test_unit_share_matches_omission_in_dispatch_and_economics(fixed_thermo, engine):
    cfg = RunConfig(hours=2, solver=engine)
    case = plant(150, profile=[2, 1], heat_profile=[1, 1], electricity=70)
    implicit = solve(case, config=cfg)
    explicit = solve(with_share(deepcopy(case), 1), config=cfg)
    assert implicit.optimal and implicit.accounting_ok and explicit.optimal and explicit.accounting_ok
    assert implicit.objective == explicit.objective
    assert 'steam_share' not in implicit.document['generator'][0]
    assert explicit.document['generator'][0].pop('steam_share') == 1
    for result in (implicit, explicit):
        result.document.pop('provenance')
        result.document['solver'].pop('stat_time')
    assert implicit.document == explicit.document


def test_each_supplier_has_its_own_steam_share(fixed_thermo):
    case = with_share(plant(200), 0.5)
    case['generator'].append(dict(turbine(), iden='other', var_cost_prod=10, steam_share=1))
    case['p2x'][0]['supply_sources'].append('other')
    result = solve(case, config=RunConfig(hours=1))
    assert result.optimal and result.accounting_ok
    first, second = result.document['generator']
    assert first['h_prod'] == pytest.approx([100]) and first['e_prod'] == pytest.approx([90])
    assert second['h_prod'] == pytest.approx([100]) and second['e_prod'] == pytest.approx([40])
    assert result.objective == pytest.approx(3 * 100 + 10 * 50)


def test_checker_applies_the_steam_share_to_extraction(fixed_thermo, tmp_path):
    script = Path(__file__).resolve().parents[1] / 'tools' / 'check_invariants.py'
    spec = importlib.util.spec_from_file_location('independent_checker', script)
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    result = solve(with_share(plant(100), 0.5), config=RunConfig(hours=1))
    assert_operating_point(result, [90], [100])
    path = tmp_path / 'result.json'
    path.write_text(json.dumps(result.document))
    assert checker.check(path)[0] == []
    result.document['generator'][0]['e_prod'] = [85]
    path.write_text(json.dumps(result.document))
    assert 'turbine: steam extraction exceeds inlet flow (hour 0)' in checker.check(path)[0]


def test_electric_only_operation_preserves_declared_share(fixed_thermo):
    case = system(generators=[turbine(cf=0.5)], e_total=50, e_kwargs={'l_ns': (0, 0)})
    cfg = RunConfig(hours=1)
    for kind in ('elec', 'elec + ther'):
        case['generator'][0]['type'] = kind
        result = solve(with_share(case, 0.5), config=cfg)
        assert result.optimal and result.accounting_ok
        unit, = result.document['generator']
        assert unit['steam_share'] == 0.5 and unit['type'] == 'elec'
        assert unit['e_prod'] == pytest.approx([50]) and unit['h_prod'] == []
        assert result.objective == pytest.approx(150)
