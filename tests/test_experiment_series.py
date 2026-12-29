import frameCraftSim as sim


def test_trial_reset_keeps_series_running_and_restores_seed():
    simulation = sim.Simulation({
        "schemaVersion": "0.1",
        "world": {"fixed_dt": 0.1},
        "objects": [],
        "seed": 42,
    })
    series = sim.ExperimentSeries().repeat(2, seed=10)

    assert series.run(simulation, duration=0.1, measure=["time"])
    assert series.running()
    simulation.update(0.1)
    simulation.update(0.1)

    assert series.finished()
    assert [row["seed"] for row in series.results()] == [10, 11]
    assert series.series("time") == [0.1, 0.1]
    assert simulation.seed == 42


def test_prepare_trial_resets_simulation_without_stopping_experiment():
    simulation = sim.Simulation({
        "schemaVersion": "0.1",
        "world": {"fixed_dt": 0.1},
        "objects": [],
        "seed": 42,
    })
    series = sim.ExperimentSeries().repeat(2, seed=10)

    assert series.run(simulation, duration=0.1, measure=["time"])
    assert simulation._experiment is series
    assert simulation.seed == 10
    assert series.running()

    simulation.update(0.1)
    assert series.running()
    assert series.completed() == 1
    assert simulation.seed == 10
    simulation.update(0.1)
    assert series.finished()
    assert simulation.seed == 42
    assert series.series("time") == [0.1, 0.1]
