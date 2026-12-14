"""The portable run contract, using a short real solve."""

import hashlib
import json

import pytest

from ies_optimiser import RunConfig, api, read_bundle, save_bundle
from ies_optimiser import bundle, cli, fcn, schemas
from conftest import generator, system


def _case(tmp_path):
    profile = tmp_path / 'sun.csv'
    profile.write_text('\n'.join(['1'] * 24), encoding='utf-8')
    floors = tmp_path / 'floors.csv'
    floors.write_text('\n'.join(['0.9'] * 24), encoding='utf-8')
    doc = api.to_canonical(system(generators=[generator('solar', fix=1, var=10, c_prod=1,
                                                        profile='sun.csv')], e_total=24))
    case = tmp_path / 'case.json'
    case.write_text(json.dumps(doc), encoding='utf-8')
    return case


@pytest.mark.parametrize('engine', ['GLOP', 'CLP'])
def test_bundle_is_portable_and_replayable(tmp_path, engine):
    case = _case(tmp_path)
    directory = tmp_path / 'run'
    manifest = save_bundle(case, directory, options={'hourly-coverage-floor': 'floors.csv'},
                           config=RunConfig(hours=24, solver=engine))
    assert manifest['outcome'] == 'success'
    assert read_bundle(directory) == manifest
    saved = json.loads((directory / 'inputs/config.json').read_text())
    assert saved['solver'] == engine
    replay = api.solve(directory / 'inputs/case.json', options=json.loads(
        (directory / 'inputs/options.json').read_text()), config=RunConfig(**saved))
    original = json.loads((directory / 'result.json').read_text())
    assert replay.optimal and replay.accounting_ok
    assert replay.document['provenance']['solver'] == original['provenance']['solver'] == engine
    assert replay.document['provenance']['solver_version'] == original['provenance']['solver_version']
    assert replay.document['system']['cost'] == pytest.approx(original['system']['cost'])
    assert manifest['profile_references'][0]['declared'] == 'sun.csv'
    with pytest.raises(FileExistsError):
        save_bundle(case, directory, config=RunConfig(hours=24))


def _rewrite_indexed_file(directory, relative, update):
    path = directory / relative
    document = json.loads(path.read_text())
    update(document)
    data = json.dumps(document).encode()
    path.write_bytes(data)
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    manifest['files'][relative].update(sha256=hashlib.sha256(data).hexdigest(), size_bytes=len(data))
    manifest_path.write_text(json.dumps(manifest), encoding='utf-8')
    return manifest


def test_old_bundle_defaults_to_glop_without_initialising_a_solver(tmp_path, monkeypatch):
    directory = tmp_path / 'old'
    save_bundle(_case(tmp_path), directory, config=RunConfig(hours=24))
    _rewrite_indexed_file(directory, 'inputs/config.json', lambda cfg: cfg.pop('solver'))
    manifest = _rewrite_indexed_file(directory, 'result.json',
                                     lambda doc: doc['provenance'].pop('solver_version'))

    def unavailable(_name):
        pytest.fail('verifying a bundle must not initialise a solver')

    monkeypatch.setattr(api.pywraplp.Solver, 'CreateSolver', unavailable)
    assert read_bundle(directory) == manifest


@pytest.mark.parametrize(('relative', 'update', 'message'), [
    ('inputs/config.json', lambda cfg: cfg.update(solver='CLP'), 'replay solver differs'),
    ('inputs/config.json', lambda cfg: cfg.update(solver='PDLP'), 'replay solver differs'),
    ('result.json', lambda doc: doc['provenance'].update(solver='CLP'), 'replay solver differs'),
    ('result.json', lambda doc: doc['provenance'].pop('solver_version'), 'solver version is missing'),
])
def test_mismatched_solver_metadata_is_refused(tmp_path, relative, update, message):
    directory = tmp_path / 'run'
    save_bundle(_case(tmp_path), directory, config=RunConfig(hours=24))
    _rewrite_indexed_file(directory, relative, update)
    with pytest.raises(ValueError, match=message):
        read_bundle(directory)


def test_bundle_detects_changed_bytes(tmp_path):
    case = _case(tmp_path)
    directory = tmp_path / 'run'
    save_bundle(case, directory, config=RunConfig(hours=24))
    next((directory / 'inputs/profiles').glob('*.csv')).write_text('0\n', encoding='utf-8')
    with pytest.raises(ValueError, match='bundle file changed'):
        read_bundle(directory)


def test_bundle_refuses_profile_changed_during_solve(tmp_path, monkeypatch):
    case = _case(tmp_path)
    real_provenance = fcn.provenance

    def provenance_after_change(*args, **kwargs):
        (tmp_path / 'sun.csv').write_text('\n'.join(['0.5'] * 24), encoding='utf-8')
        return real_provenance(*args, **kwargs)

    monkeypatch.setattr(fcn, 'provenance', provenance_after_change)
    with pytest.raises(ValueError, match='profile changed during the run'):
        save_bundle(case, tmp_path / 'run', config=RunConfig(hours=24))
    assert not (tmp_path / 'run').exists()


@pytest.mark.parametrize('floor', [0.9, [0.9] * 24])
def test_inline_coverage_floor_replays(tmp_path, floor):
    case = _case(tmp_path)
    directory = tmp_path / 'run'
    save_bundle(case, directory, options={'hourly-coverage-floor': floor}, config=RunConfig(hours=24))
    assert read_bundle(directory)['outcome'] == 'success'
    assert not (directory / 'inputs/coverage-floor-source.csv').exists()


def test_non_optimal_bundle_has_no_numerical_result(tmp_path):
    doc = api.to_canonical(system(generators=[generator('small', c_prod=0.5, l_prod=[0, 0.5])],
                                  e_total=24, e_kwargs={'l_ns': [0, 0]}))
    case = tmp_path / 'case.json'
    case.write_text(json.dumps(doc), encoding='utf-8')
    directory = tmp_path / 'run'
    manifest = save_bundle(case, directory, config=RunConfig(hours=24))
    assert manifest['outcome'] == 'non_optimal'
    result = json.loads((directory / 'result.json').read_text())
    assert result['solver']['stat_succ'] == 0 and 'system' not in result
    assert read_bundle(directory)['outcome'] == 'non_optimal'


def test_guide_options_schema_and_json_refusal(tmp_path, capsys):
    assert cli.main(['guide']) == 0
    assert 'Validate, run and keep evidence' in capsys.readouterr().out
    assert cli.main(['schema', 'options']) == 0
    schema = json.loads(capsys.readouterr().out)
    assert 'hourly-coverage-floor' in schema['properties']
    assert schema == json.loads(schemas.generate('options'))
    assert cli.main(['run', str(tmp_path / 'missing.json'), '--output', str(tmp_path / 'run'), '--json']) == 1
    refusal = json.loads(capsys.readouterr().out)
    assert refusal['outcome'] == 'input_invalid' and refusal['diagnostics'][0]['code'] == 'input.unreadable'
    assert not (tmp_path / 'run').exists()


def test_run_command_reports_the_bundle_outcome_as_json(tmp_path, capsys, monkeypatch):
    captured = {}

    def save(case, directory, *, options, config):
        captured.update(case=case, directory=directory, options=options, config=config)
        return {'outcome': 'success', 'status': 'optimal'}

    monkeypatch.setattr(bundle, 'save_bundle', save)
    directory = tmp_path / 'run'
    assert cli.main(['run', 'case.json', '--output', str(directory), 'hourly-coverage-floor=0.9', '--json']) == 0
    document = json.loads(capsys.readouterr().out)
    assert document == {'command': 'run', 'outcome': 'success', 'status': 'optimal',
                        'bundle': str(directory), 'diagnostics': []}
    assert captured['options'] == {'hourly-coverage-floor': 0.9}
    assert captured['config'].hours == 8760


def test_explicit_steam_share_survives_coupled_bundle_replay(tmp_path, monkeypatch):
    from conftest import demand_x, p2x

    monkeypatch.setattr(fcn, 'thermo', lambda *args, **kwargs: (0.1, 2.0, False))
    unit = generator('steam', var=3, c_prod=100, kind='elec + ther', turbine=(290, 70), cond=0.05)
    unit['steam_share'] = 0.5
    case = api.to_canonical(system(
        generators=[unit], p2xs=[p2x('med', 0, c_prod=100, c_strg=0, kind='elec + ther',
                                     ther_use=1, sources=['steam'], temperature=80)],
        xs=[demand_x('water', 100, ['med'], l_ns=(0, 0))]))
    filename = tmp_path / 'source.json'
    filename.write_text(json.dumps(case))
    directory = tmp_path / 'bundle'
    cfg = RunConfig(hours=1)
    manifest = save_bundle(filename, directory, config=cfg)
    assert read_bundle(directory) == manifest
    replay_case = directory / 'inputs/case.json'
    original = json.loads((directory / 'result.json').read_text())
    replayed = api.solve(replay_case, config=cfg)
    assert replayed.optimal and replayed.accounting_ok
    assert replayed.objective == pytest.approx(300)
    assert api.load_input(replay_case)['generator'][0]['steam_share'] == 0.5
    assert original['generator'][0]['steam_share'] == 0.5
    assert replayed.document['generator'][0] == original['generator'][0]


@pytest.mark.parametrize('unsafe_section', ['flex', 'p2x', None])
def test_open_inventory_bundle_config_and_replay(tmp_path, unsafe_section):
    from ies_optimiser.errors import InputError
    from conftest import demand_x, flex, p2x

    case = system(
        flexes=[flex('battery', c_strg=-1 if unsafe_section == 'flex' else 2, rte=1, hours=1,
                     charge_allowed=False, inflow_profile='')],
        p2xs=[p2x('process', elec_use=0, c_prod=0, c_strg=-1 if unsafe_section == 'p2x' else 2)],
        e_total=1, xs=[demand_x('water', 1, ['process'])],
    )
    path = tmp_path / 'case.json'
    path.write_text(json.dumps(api.to_canonical(case)))
    bundle_dir = tmp_path / 'bundle'
    cfg = RunConfig(hours=1, storage_closes_the_year=False)
    if unsafe_section is not None:
        with pytest.raises(InputError) as error:
            save_bundle(path, bundle_dir, config=cfg)
        [diagnostic] = error.value.diagnostics
        assert diagnostic.code == 'storage.open_initial_stock'
        assert diagnostic.path == f'/{unsafe_section}/0/soc_ini'
        assert not bundle_dir.exists()
        return

    manifest = save_bundle(path, bundle_dir, config=cfg)
    assert read_bundle(bundle_dir) == manifest and manifest['outcome'] == 'success'
    options = json.loads((bundle_dir / 'inputs/options.json').read_text())
    saved_cfg = json.loads((bundle_dir / 'inputs/config.json').read_text())
    stored = json.loads((bundle_dir / 'result.json').read_text())
    replayed = api.solve(bundle_dir / 'inputs/case.json', options=options, config=RunConfig(**saved_cfg))
    assert replayed.optimal and replayed.accounting_ok
    assert saved_cfg['storage_closes_the_year'] is False
    assert replayed.document['provenance']['storage_closes_the_year'] is False
    assert replayed.document['flex'][0]['e_disc'] == stored['flex'][0]['e_disc'] == [1]
    assert replayed.document['p2x'][0]['x_supp'] == stored['p2x'][0]['x_supp'] == [1]
