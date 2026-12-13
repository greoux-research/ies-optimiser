"""Qualify the public solver interface with hand-checkable linear programmes."""

from dataclasses import FrozenInstanceError, replace

from ortools.init.python import init as ortools_init
from ortools.linear_solver import pywraplp
import pytest

from conftest import demand_x, flex, generator, p2x, system
from ies_optimiser import InputError, RunConfig, api, solve, validate
from ies_optimiser import fcn, opt


@pytest.fixture(params=['GLOP', 'CLP'])
def engine(request):
    return request.param


def _case(demand, generators):
    return system(generators=generators, e_total=sum(demand),
                  e_kwargs={'profile': demand, 'l_ns': (0, 0)})


def _optimal(case, cfg, options=None):
    result = solve(case, config=cfg, options=options)
    assert result.optimal and result.accounting_ok
    return result


def test_runconfig_preserves_old_positional_arguments():
    cfg = RunConfig(24, False, fcn.Thermo_bin, 10, None)
    assert (cfg.hours, cfg.storage_closes_the_year, cfg.thermo_bin, cfg.thermo_timeout,
            cfg.profile_base, cfg.solver) == (24, False, fcn.Thermo_bin, 10, None, 'GLOP')
    assert replace(cfg, solver=' clp ').solver == 'CLP'
    with pytest.raises(FrozenInstanceError):
        cfg.solver = 'CLP'


@pytest.mark.parametrize('bad', [None, False, 7, '', '  ', 'bogus', 'PDLP', 'HIGHS_LP', 'CBC'])
def test_invalid_solver_is_refused(bad):
    with pytest.raises(InputError) as error:
        RunConfig(solver=bad)
    diag, = error.value.diagnostics
    assert (diag.code, diag.layer, diag.field, diag.entity) == (
        'config.invalid', 'configuration', 'solver', 'RunConfig')


def test_unavailable_solver_has_a_diagnostic_in_validate_and_solve(engine, monkeypatch):
    cfg = RunConfig(hours=24, solver=engine)
    case = _case([4] * 24, [generator('g', var=3, c_prod=10)])
    attempts = []

    def unavailable(name):
        attempts.append(name)
        return None

    monkeypatch.setattr(api.pywraplp.Solver, 'CreateSolver', unavailable)
    report = validate(case, config=cfg)
    assert not report.valid
    with pytest.raises(InputError) as error:
        solve(case, config=cfg)
    assert attempts == [engine, engine]
    diagnostic, = report.diagnostics
    assert diagnostic == error.value.diagnostics[0]
    assert (diagnostic.code, diagnostic.layer, diagnostic.field, diagnostic.entity) == (
        'config.invalid', 'configuration', 'solver', 'RunConfig')
    assert 'unavailable' in diagnostic.message and engine in diagnostic.message


def test_default_and_explicit_glop_identical():
    case = _case([4] * 24, [generator('g', var=3, c_prod=10)])
    default = _optimal(case, RunConfig(hours=24))
    explicit = _optimal(case, RunConfig(hours=24, solver='GLOP'))
    assert default.objective == explicit.objective
    for result in (default, explicit):
        result.document['solver'].pop('stat_time')
        result.document['provenance'].pop('run_utc')
    assert default.document == explicit.document


def test_optimum_balance_dual_and_backend_provenance(engine, monkeypatch):
    cfg = RunConfig(hours=24, solver=engine)
    unit = generator('g', var=3, c_prod=10)
    create = pywraplp.Solver.CreateSolver
    invoked = []

    def spy(name):
        backend = create(name)
        assert backend is not None
        invoked.append((name, backend.SolverVersion()))
        return backend

    monkeypatch.setattr(pywraplp.Solver, 'CreateSolver', spy)
    case = _case([4] * 24, [unit])
    assert validate(case, config=cfg).valid
    result = _optimal(case, cfg)
    bumped = _optimal(_case([4.01] + [4] * 23, [unit]), cfg)
    provenance = result.document['provenance']
    assert invoked == [(engine, provenance['solver_version'])] * 3
    assert provenance['solver'] == engine
    assert provenance['ortools'] == ortools_init.OrToolsVersion.version_string()
    assert result.objective == pytest.approx(288)
    assert (bumped.objective - result.objective) / 0.01 == pytest.approx(3)
    shadow = result.document['demand']['e']['shadow_prices']
    assert shadow['demand_match'] == pytest.approx([3] * 24)
    assert shadow['demand_marginal'] == pytest.approx([3] * 24)


def test_infeasible_result_stamps_the_actual_solver(engine):
    case = _case([4] * 24, [generator('g', var=3, c_prod=2)])
    result = solve(case, config=RunConfig(hours=24, solver=engine))
    assert not result.optimal and result.status == 'infeasible'
    assert result.objective is None and result.accounting_ok is None
    assert 'system' not in result.document
    provenance = result.document['provenance']
    assert provenance['solver'] == engine
    assert provenance['solver_version'] == pywraplp.Solver.CreateSolver(engine).SolverVersion()
    assert provenance['ortools'] == ortools_init.OrToolsVersion.version_string()


def test_raising_the_cheap_unit_limit_saves_five_per_hour(engine):
    cfg = RunConfig(hours=24, solver=engine)
    dear = generator('dear', var=8, c_prod=10)
    base, raised = [_optimal(_case([4] * 24, [generator('cheap', var=3, c_prod=limit), dear]), cfg)
                    for limit in (2, 3)]
    assert base.objective == pytest.approx(24 * (2 * 3 + 2 * 8))
    assert (raised.objective - base.objective) / 24 == pytest.approx(-5)
    shadow = base.document['demand']['e']['shadow_prices']
    assert shadow['demand_match'] == pytest.approx([8] * 24)


def test_native_reduced_cost_and_demand_marginal(engine, monkeypatch):
    cfg = RunConfig(hours=1, solver=engine)
    native = []
    real_run = opt.run

    def capture(solver, case, opts, stats):
        ok = real_run(solver, case, opts, stats)
        if ok:
            native.append(case['demand']['e']['output_ns'][0].reduced_cost())
        return ok

    monkeypatch.setattr(opt, 'run', capture)

    def case(demand):
        return system(generators=[generator('g', var=100, c_prod=3)],
                      p2xs=[p2x('process', elec_use=1, c_prod=1, c_strg=0)],
                      xs=[demand_x('water', 1, ['process'], var_cost_ns=10000)],
                      e_total=demand, e_kwargs={'var_cost_ns': 10})

    base = _optimal(case(1), cfg)
    bumped = _optimal(case(1.01), cfg)
    shadow = base.document['demand']['e']['shadow_prices']
    assert native == pytest.approx([-90, -90])  # shortage objective coefficient minus row dual
    assert shadow['demand_match'] == pytest.approx([100])
    assert shadow['demand_marginal'] == pytest.approx([10])
    assert (bumped.objective - base.objective) / 0.01 == pytest.approx(10)


def test_binding_and_slack_cap_duals(engine):
    case = system(generators=[generator('dirty', var=3, emis=1, c_prod=10),
                              generator('clean', var=12, c_prod=10)],
                  e_total=4, e_kwargs={'var_cost_ns': 8})
    cfg = RunConfig(hours=1, solver=engine)
    tight_options = {'carbon-constraint': 0.5, 'non-served-power-constraint': 0.25}
    loose_options = {'carbon-constraint': 2, 'non-served-power-constraint': 0.5}
    tight = _optimal(case, cfg, tight_options)
    loose = _optimal(case, cfg, loose_options)
    assert tight.objective == pytest.approx(26)  # two dirty, one clean, one unmet
    assert loose.objective == pytest.approx(12)  # four dirty
    for name, option, dual in (('carbon', 'carbon-constraint', -9),
                               ('reliability', 'non-served-power-constraint', -4)):
        detail = f'{name}_cap_detail'
        strict = tight.document['demand']['e']['shadow_prices'][detail]
        slack = loose.document['demand']['e']['shadow_prices'][detail]
        assert strict['binding'] and strict['raw_dual'] == pytest.approx(dual)
        assert not slack['binding'] and slack['raw_dual'] == pytest.approx(0)
        relaxed = _optimal(case, cfg, {**tight_options, option: tight_options[option] + 0.001})
        assert (relaxed.objective - tight.objective) / 0.004 == pytest.approx(dual)


def test_storage_heat_and_process_load(engine):
    case = system(
        generators=[generator('chp', kind='elec + ther', c_prod=10, var=3,
                              turbine=(290, 70), cond=0.05)],
        flexes=[flex('store', c_strg=4, hours=1, rte=1, inflow_total=2, charge_allowed=False)],
        p2xs=[p2x('process', elec_use=0.5, kind='elec + ther', ther_use=1,
                 sources=['chp'], temperature=80, c_prod=1, c_strg=0)],
        xs=[demand_x('water', 2, ['process'], l_ns=(0, 0))], e_total=8, e_kwargs={'l_ns': (0, 0)})
    result = _optimal(case, RunConfig(hours=2, solver=engine))
    doc = result.document
    gen, = doc['generator']
    store, = doc['flex']
    process, = doc['p2x']
    assert gen['h_prod'] == pytest.approx([1, 1])
    assert process['x_prod'] == pytest.approx([1, 1])
    assert process['x_supp'] == pytest.approx([1, 1])
    assert sum(store['e_disc']) == pytest.approx(2)
    assert store['e_strg'][-1] == pytest.approx(2)
    assert sum(gen['e_prod']) == pytest.approx(7)  # demand 8 + process use 1 - storage discharge 2
    assert result.objective == pytest.approx(3 * (7 + 2 * gen['a']))
