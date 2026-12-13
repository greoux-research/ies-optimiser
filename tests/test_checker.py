"""Corrupt one field of a real short-horizon result at a time."""
import bz2
from copy import deepcopy
import gzip
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

from conftest import demand_x, flex, generator, p2x, system
from ies_optimiser import RunConfig, solve
from ies_optimiser import fcn


SCRIPT = Path(__file__).resolve().parents[1] / 'tools' / 'check_invariants.py'
SPEC = importlib.util.spec_from_file_location('independent_checker', SCRIPT)
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


def checked(path, document):
    path.write_text(json.dumps(document), encoding='utf-8')
    return checker.check(path)[0]


def solved(case, *, options=None, **config):
    result = solve(case, options=options, config=RunConfig(hours=2, **config))
    assert result.optimal and result.accounting_ok
    return result.document


@pytest.fixture
def valid_result(monkeypatch):
    monkeypatch.setattr(fcn, 'thermo', lambda *args, **kwargs: (0.25, 1.5, False))
    case = system(
        generators=[
            generator('gen', c_prod=8, l_prod=(4, 10), cf=0.75, profile=[3, 1], var=1, emis=2),
            generator('chp', c_prod=8, l_prod=(4, 10), cf=0.75, profile=[3, 1],
                      var=3, emis=4, kind='elec + ther', turbine=(564, 152), cond=0.05),
        ],
        flexes=[
            flex('reservoir', c_strg=6, l_strg=(5, 8), hours=2, rte=1,
                 soc_min=0.25, soc_max=0.75, inflow_total=2, inflow_profile=[1, 3],
                 charge_allowed=False),
        ],
        p2xs=[
            p2x('med', 0.5, c_prod=6, c_strg=6, l_prod=(5, 8), l_strg=(5, 8),
                cf=0.75, kind='elec + ther', ther_use=1, sources=['chp'], temperature=80),
        ],
        e_total=8,
        e_kwargs={'l_ns': (0.25, 2)},
        xs=[demand_x('water', 6, ['med'], profile=[2, 1], l_ns=(0.25, 1.5))],
    )
    case['p2x'][0]['profile'] = [3, 1]
    return solved(case, options={'hourly-coverage-floor': [0.5, 0.75],
                                 'carbon-constraint': 20, 'non-served-power-constraint': 0.5})


def set_field(document, path, value):
    target = document
    for part in path[:-1]:
        target = target[part]
    target[path[-1]] = value


@pytest.mark.parametrize(('path', 'value', 'diagnostic'), [
    pytest.param(('generator', 0, 'c_prod'), 3, 'gen: capacity outside l_prod', id='generator-capacity'),
    pytest.param(('generator', 0, 'e_prod', 0), -1, 'gen: negative electricity output', id='generator-negative'),
    pytest.param(('generator', 0, 'e_prod', 0), 8.25, 'gen: generator nameplate exceeded', id='generator-nameplate'),
    pytest.param(('generator', 0, 'e_prod', 1), 3.25, 'gen: generator availability exceeded', id='generator-availability'),
    pytest.param(('generator', 1, 'e_prod', 0), lambda doc: 8.25 - 0.25 * doc['generator'][1]['h_prod'][0],
                 'chp: generator nameplate exceeded', id='cogeneration-nameplate'),
    pytest.param(('generator', 1, 'h_prod', 0), -1, 'chp: negative heat output', id='heat-negative'),
    pytest.param(('generator', 1, 'h_prod', 0), 12.5, 'chp: h > b C', id='heat-nameplate'),
    pytest.param(('generator', 1, 'h_prod', 1), 4.75, 'chp: h > b cf C', id='heat-availability'),
    pytest.param(('p2x', 0, 'c_prod'), 9, 'med: capacity outside l_prod', id='ptx-production-capacity'),
    pytest.param(('p2x', 0, 'c_strg'), 4, 'med: capacity outside l_strg', id='ptx-storage-capacity'),
    pytest.param(('p2x', 0, 'x_prod', 0), 6.25, 'med: PtX nameplate exceeded', id='ptx-nameplate'),
    pytest.param(('p2x', 0, 'x_prod', 1), 2.5, 'med: PtX availability exceeded', id='ptx-availability'),
    pytest.param(('p2x', 0, 'x_prod', 0), -1, 'med: negative production', id='ptx-negative-production'),
    pytest.param(('p2x', 0, 'x_supp', 0), -1, 'med: negative delivery', id='ptx-negative-delivery'),
    pytest.param(('p2x', 0, 'x_strg', 0), -1, 'med: negative inventory', id='ptx-negative-inventory'),
    pytest.param(('p2x', 0, 'x_strg', 0), 7, 'med: inventory above c_strg', id='ptx-inventory-limit'),
    pytest.param(('p2x', 0, 'x_strg', 0), 5, 'med: inventory transition', id='ptx-transition'),
    pytest.param(('p2x', 0, 'pow_use_ther_prod'), 10, 'med: heat balance violated', id='heat-balance'),
    pytest.param(('p2x', 0, 'heat_surplus', 0), 99, 'reported med: heat surplus differs', id='heat-surplus'),
    pytest.param(('flex', 0, 'c_strg'), 4, 'reservoir: capacity outside l_strg', id='electric-storage-capacity'),
    pytest.param(('flex', 0, 'e_char', 0), -1, 'reservoir: negative charge', id='charge-negative'),
    pytest.param(('flex', 0, 'e_disc', 0), -1, 'reservoir: negative discharge', id='discharge-negative'),
    pytest.param(('flex', 0, 'e_disc', 0), 4, 'reservoir: power above capacity / duration', id='discharge-power'),
    pytest.param(('flex', 0, 'e_char', 0), 4, 'reservoir: power above capacity / duration', id='charge-power'),
    pytest.param(('flex', 0, 'e_char', 0), 0.1, 'reservoir: charging prohibited', id='no-grid-charge'),
    pytest.param(('flex', 0, 'e_spil', 0), -0.5, 'reservoir: negative spillage', id='negative-spillage'),
    pytest.param(('flex', 0, 'e_spil', 0), 5, 'reservoir: storage transition', id='spillage-transition'),
    pytest.param(('flex', 0, 'inflow_total'), 0, 'reservoir: storage transition', id='removed-inflow'),
    pytest.param(('flex', 0, 'inflow_profile'), [3, 1], 'reservoir: storage transition', id='inflow-shape'),
    pytest.param(('flex', 0, 'e_strg', 0), 1, 'reservoir: SOC below minimum', id='soc-minimum'),
    pytest.param(('flex', 0, 'e_strg', 0), 5, 'reservoir: SOC above maximum', id='soc-maximum'),
    pytest.param(('demand', 'e', 'output_ns', 0), 0, 'electricity: unmet below l_ns lower bound', id='electric-lower'),
    pytest.param(('demand', 'e', 'output_ns', 0), 3, 'electricity: unmet above l_ns upper bound', id='electric-upper'),
    pytest.param(('demand', 'e', 'output_ns', 0), 5, 'electricity: unmet above hourly demand', id='electric-demand'),
    pytest.param(('demand', 'e', 'output_ns', 1), 1.25, 'hourly coverage floor violated', id='hourly-floor'),
    pytest.param(('demand', 'e', 'total'), 80, 'electricity balance violated', id='electric-balance'),
    pytest.param(('demand', 'e', 'surplus', 0), 99, 'reported electricity surplus differs', id='electric-surplus'),
    pytest.param(('demand', 'x', 0, 'output_ns', 0), 0, 'water: unmet below l_ns lower bound', id='product-lower'),
    pytest.param(('demand', 'x', 0, 'output_ns', 0), 2, 'water: unmet above l_ns upper bound', id='product-upper'),
    pytest.param(('demand', 'x', 0, 'output_ns', 0), 5, 'water: unmet above hourly demand', id='product-demand'),
    pytest.param(('demand', 'x', 0, 'total'), 60, 'water: product balance violated', id='product-balance'),
    pytest.param(('demand', 'x', 0, 'surplus', 0), 99, 'reported water: product surplus differs', id='product-surplus'),
    pytest.param(('provenance', 'options', 'carbon-constraint'), 0, 'carbon cap exceeded', id='carbon-cap'),
    pytest.param(('provenance', 'options', 'non-served-power-constraint'), 0, 'reliability cap exceeded', id='annual-reliability-cap'),
    pytest.param(('provenance', 'storage_closes_the_year'), None, 'terminal closure unverified', id='missing-closure-setting'),
    pytest.param(('provenance', 'options', 'hourly-coverage-floor', 1), 0,
                 'hourly coverage floor unverified: effective values SHA-256 mismatch', id='floor-digest'),
    pytest.param(('provenance', 'hourly_coverage_floor'), None, 'hourly coverage floor unverified', id='floor-missing-origin'),
    pytest.param(('demand', 'e', 'output_ns'), [0.25], 'expected 2 finite hourly values', id='series-length'),
    pytest.param(('demand', 'e', 'output_ns', 0), float('nan'), 'Out of range float values', id='nonfinite-series'),
    pytest.param(('system', 'cost'), 99, '!= recomputed', id='system-cost'),
    pytest.param(('system', 'emis'), 99, 'emissions 99 != recomputed', id='system-emissions'),
    pytest.param(('system', 'unallocated', 'cost'), 99, 'cost does not reconcile', id='cost-reconciliation'),
    pytest.param(('system', 'unallocated', 'emis'), 99, 'emissions do not reconcile', id='emissions-reconciliation'),
    pytest.param(('system', 'checks', 'objective_reconciliation', 'ok'), False,
                 'objective_reconciliation (IES Optimiser) failed', id='objective-reconciliation'),
    pytest.param(('solver', 'stat_status'), 'infeasible', 'solver not optimal', id='solver-status'),
    pytest.param(('system', 'accounting_ok'), False, 'system.accounting_ok is false', id='accounting-flag'),
])
def test_valid_result_and_single_field_corruption(valid_result, tmp_path, path, value, diagnostic):
    result_path = tmp_path / 'result.json'
    assert checked(result_path, valid_result) == []
    corrupted = deepcopy(valid_result)
    set_field(corrupted, path, value(valid_result) if callable(value) else value)
    if path != ('system', 'accounting_ok'):
        assert corrupted['system']['accounting_ok'] is True
    failures = checked(result_path, corrupted)
    assert any(diagnostic in failure for failure in failures), failures
    if diagnostic.endswith('nameplate exceeded') or diagnostic.endswith('h > b C'):
        assert not any('availability exceeded' in message or 'h > b cf C' in message
                       for message in failures), failures


@pytest.mark.parametrize('storage', ['electricity', 'product'])
def test_terminal_closure_depends_on_run_config(tmp_path, storage):
    if storage == 'electricity':
        case = system(e_total=2, flexes=[flex('store', c_strg=4, hours=1, rte=1, charge_allowed=False)])
        group, key, unmet = 'flex', 'e_strg', lambda doc: doc['demand']['e']['output_ns']
    else:
        case = system(p2xs=[p2x('store', 0.5, c_prod=0, c_strg=4)],
                      xs=[demand_x('water', 2, ['store'])])
        group, key, unmet = 'p2x', 'x_strg', lambda doc: doc['demand']['x'][0]['output_ns']
    closed = solved(case)
    opened = solved(case, storage_closes_the_year=False)
    assert closed[group][0][key][-1] == 2  # 4 capacity * 0.5 initial fraction
    assert opened[group][0][key][-1] == 0  # meets two unit demands from initial inventory
    assert unmet(closed) == [1, 1] and unmet(opened) == [0, 0]
    result_path = tmp_path / 'result.json'
    assert checked(result_path, closed) == []
    assert checked(result_path, opened) == []
    corrupted = deepcopy(opened)
    corrupted['provenance']['storage_closes_the_year'] = True
    assert checked(result_path, corrupted) == ['store: year not closed']


def test_empty_supply_and_zero_demand(tmp_path):
    case = system(e_total=0, xs=[demand_x('water', 2, [], profile=[0, 1]),
                                demand_x('hydrogen', 0, [], profile='missing-but-unused.csv')])
    result = solved(case, options={'hourly-coverage-floor': 1})
    electric, water = result['demand']['e'], result['demand']['x'][0]
    assert electric['output_ns'] == [0, 0] and water['output_ns'] == [0, 2]
    path = tmp_path / 'result.json'
    assert checked(path, result) == []
    corrupted = deepcopy(result)
    corrupted['demand']['e']['output_ns'][0] = 0.25
    assert 'electricity: unmet above hourly demand (hour 0)' in checked(path, corrupted)
    del result['provenance']['storage_closes_the_year']
    assert checked(path, result) == []


def test_fixed_capacity_outside_optimisation_bounds_uses_verified_source(tmp_path):
    case = system(generators=[generator('fixed', c_prod=5, l_prod=(0, 4))])
    source = tmp_path / 'input.json'
    source.write_text(json.dumps(case), encoding='utf-8')
    result = solved(source)
    path = tmp_path / 'result.json'
    assert checked(path, result) == []
    source.write_text('{}', encoding='utf-8')
    assert checked(path, result) == ['fixed: capacity outside l_prod (fixed input unavailable)']


@pytest.mark.parametrize('role', ['generator', 'PtX', 'electricity', 'product', 'inflow'])
def test_consumed_profile_has_no_fallback(tmp_path, monkeypatch, role):
    profile = tmp_path / 'shape.csv'
    profile.write_text('1\n3\n', encoding='utf-8')
    case = system(generators=[generator('gen', c_prod=8)],
                  flexes=[flex('reservoir', c_strg=4, inflow_total=2, charge_allowed=False)],
                  p2xs=[p2x('ro', 0.25, c_prod=4, c_strg=2)], e_total=2,
                  xs=[demand_x('water', 2, ['ro'])])
    entity, field, label = {
        'generator': (case['generator'][0], 'profile', 'gen: availability'),
        'PtX': (case['p2x'][0], 'profile', 'ro: availability'),
        'electricity': (case['demand']['e'], 'profile', 'electricity: demand profile, shortfall and balance'),
        'product': (case['demand']['x'][0], 'profile', 'water: demand profile, shortfall and balance'),
        'inflow': (case['flex'][0], 'inflow_profile', 'reservoir: inflow profile and storage transition'),
    }[role]
    entity[field] = profile.name
    result = solved(case, profile_base=tmp_path, options={'hourly-coverage-floor': 0})
    path = tmp_path / 'result.json'
    assert checked(path, result) == []
    missing_record = deepcopy(result)
    del missing_record['provenance']['profile_files'][profile.name]
    failures = checked(path, missing_record)
    assert any(f'{label} unverified: no recorded source' in f for f in failures)
    if role == 'electricity':
        assert 'electricity: hourly coverage floor unverified: demand unavailable' in failures
    malformed = deepcopy(result)
    malformed['provenance']['profile_files'] = None
    assert any(f'{label} unverified: no recorded source' in f for f in checked(path, malformed))
    conflicting = deepcopy(result)
    conflicting['provenance']['profiles_sha256'][profile.name] = '0' * 64
    assert any('conflicting profile SHA-256 records' in f for f in checked(path, conflicting))
    other_directory = tmp_path / 'other'
    other_directory.mkdir()
    monkeypatch.chdir(other_directory)
    Path(profile.name).write_bytes(profile.read_bytes())  # exact bytes at an unrecorded location
    profile.unlink()
    assert any(f'{label} unverified:' in f for f in checked(path, result))
    profile.write_text('3\n1\n', encoding='utf-8')
    assert any(f'{label} unverified: SHA-256 mismatch' in f for f in checked(path, result))


@pytest.mark.parametrize('form', ['scalar', 'list', 'csv'])
def test_floor_source_and_values(tmp_path, form):
    csv = tmp_path / 'floor.csv'
    csv.write_text('0.5\n0.5\n', encoding='utf-8')
    option = {'scalar': 0.5, 'list': [0.5, 0.5], 'csv': csv.name}[form]
    case = system(generators=[generator('gen', c_prod=4, var=10)], e_total=4,
                  e_kwargs={'var_cost_ns': 1})
    result = solved(case, profile_base=tmp_path, options={'hourly-coverage-floor': option})
    assert result['demand']['e']['output_ns'] == [1, 1]
    path = tmp_path / 'result.json'
    assert checked(path, result) == []
    corrupted = deepcopy(result)
    corrupted['demand']['e']['output_ns'][1] = 1.25
    assert 'electricity: hourly coverage floor violated (hour 1)' in checked(path, corrupted)
    if form == 'csv':
        csv.unlink()
        assert any('hourly coverage floor unverified' in f for f in checked(path, result))
        csv.write_text('0.5\n0.75\n', encoding='utf-8')
        assert any('hourly coverage floor unverified: SHA-256 mismatch' in f for f in checked(path, result))
    if form == 'scalar':
        corrupted = deepcopy(result)
        corrupted['provenance']['hourly_coverage_floor']['declared'] = 0.75
        assert any('differ from the declared scalar' in f for f in checked(path, corrupted))


def test_cli_refuses_empty_or_invalid_results_and_checks_rest(tmp_path, valid_result):
    empty = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True)
    assert empty.returncode == 2 and 'usage:' in empty.stderr
    malformed = tmp_path / 'malformed.json'
    malformed.write_text('{', encoding='utf-8')
    good = tmp_path / 'good.json'
    good.write_text(json.dumps(valid_result), encoding='utf-8')
    missing = tmp_path / 'absent.json'
    invalid = tmp_path / 'invalid-duration.json'
    corrupted = deepcopy(valid_result)
    corrupted['flex'][0]['hours_of_storage'] = 0
    invalid.write_text(json.dumps(corrupted), encoding='utf-8')
    mixed = subprocess.run([sys.executable, str(SCRIPT), str(malformed), str(missing), str(invalid), str(good)],
                           capture_output=True, text=True)
    assert mixed.returncode == 1
    for name in (malformed.name, missing.name, invalid.name):
        assert f'FAIL  {name}' in mixed.stdout
    assert 'PASS  good.json' in mixed.stdout


@pytest.mark.parametrize(('suffix', 'compress'), [('.gz', gzip.compress), ('.bz2', bz2.compress)])
def test_compressed_profile_identity(tmp_path, suffix, compress):
    profile = tmp_path / ('shape.csv' + suffix)
    profile.write_bytes(compress(b'1\n3\n'))
    case = system(e_total=2, e_kwargs={'profile': profile.name})
    result = solved(case, profile_base=tmp_path)
    assert result['demand']['e']['output_ns'] == [0.5, 1.5]
    path = tmp_path / 'result.json'
    assert checked(path, result) == []
    profile.write_bytes(compress(b'3\n1\n'))
    assert any('SHA-256 mismatch' in f for f in checked(path, result))


def test_flat_inflow_and_spillage_without_inflow(tmp_path):
    store = flex('store', c_strg=4, hours=1, rte=1, charge_allowed=False)
    case = system(e_total=2, flexes=[store])
    path = tmp_path / 'result.json'
    result = solved(case)
    assert checked(path, result) == []
    corrupted = deepcopy(result)
    corrupted['flex'][0]['e_spil'] = [1, 0]
    assert checked(path, corrupted) == ['store: spillage without inflow (hour 0)']
    store['inflow_total'] = 2
    result = solved(case)
    assert result['demand']['e']['output_ns'] == [0, 0]
    assert result['flex'][0]['e_disc'] == [1, 1]
    assert checked(path, result) == []
    result['flex'][0]['inflow_total'] = 1
    assert 'store: storage transition (hour 0)' in checked(path, result)
