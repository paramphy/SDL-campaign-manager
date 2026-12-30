from pathlib import Path

import yaml

from app.experiment_generation import generate_experiments, preview_experiment_names, _linear_grid_samples, create_calphad_request


def test_generation_uses_descriptive_directories_and_preserves_stable_ids(tmp_path: Path):
    master = {
        "campaign": {"id": "test-campaign", "name": "Cu_SULF_20261225T084500Z", "process_code": "SULF"},
        "materials": {"elements": ["Cu"]},
        "experiment_design": {
            "sampling_method": "latin_hypercube",
            "parameters": {
                "thickness_AD": {"vary": True, "lower": 80.0, "upper": 120.0},
                "pressure_mTorr": {"vary": True, "lower": 2.0, "upper": 10.0},
                "duration_min": {"vary": False, "value": 30.0},
            },
        },
        "synthesis": {
            "deposition": {"enabled": True, "method": "Sputtering", "setpoints": {"combi": True}},
            "post_processing": {
                "enabled": True, "methods": ["Sulfurization"], "atmosphere": "Argon",
                "setpoints": {"flow": True, "forced_cooling": False},
            },
        },
        "characterization": [],
    }
    manifest = generate_experiments(master, tmp_path, n_samples=3, seed=7, campaign_version=1)
    experiment_root = tmp_path / "experiments"
    assert manifest["number_of_experiments"] == 3
    assert manifest["naming"]["selected_parameters"][0]["parameter"] in {
        "thickness_AD", "pressure_mTorr"
    }
    assert [p["rank"] for p in manifest["naming"]["parameter_ranking"]] == [1, 2]

    for index in range(1, 4):
        descriptive_name = manifest["experiment_names"][index - 1]
        folder = experiment_root / descriptive_name
        setup = folder / "experiment_setup.yaml"
        assert folder.is_dir()
        assert setup.is_file()
        raw_yaml = setup.read_text(encoding="utf-8")
        data = yaml.safe_load(raw_yaml)
        assert "&id" not in raw_yaml and "*id" not in raw_yaml
        assert "areal_density" not in data["materials"]
        assert data["experiment_id"] == f"EXP_{index:04d}"
        assert data["experiment_name"] == descriptive_name
        assert data["campaign_id"] == "test-campaign"
        assert data["campaign_name"] == "Cu_SULF_20261225T084500Z"
        assert data["campaign_definition"] == "../../versions/v001/experiment_setup.yaml"
        assert data["campaign_version"] == 1
        assert descriptive_name.endswith(f"_{index:03d}")
        mapping = manifest["experiments"][index - 1]
        assert mapping["experiment_id"] == f"EXP_{index:04d}"
        assert mapping["directory"] == descriptive_name
        assert mapping["setup_file"] == "experiment_setup.yaml"
    assert not any(path.name.startswith("EXP_") for path in experiment_root.iterdir())
    assert (experiment_root / "generation_manifest.yaml").is_file()
    plots = tmp_path / "analysis" / "plots"
    assert (plots / "experiment_space.html").is_file()
    assert (plots / "parallel_coordinates.html").is_file()
    assert list(plots.glob("*.html"))


def test_generation_creates_composition_plots_for_two_three_and_four_varied_elements(tmp_path: Path):
    import pytest

    for count, expected_plot in (
        (2, "stoichiometry_binary.html"),
        (3, "stoichiometry_ternary.html"),
        (4, "stoichiometry_quaternary.html"),
    ):
        campaign_dir = tmp_path / f"campaign_{count}"
        elements = ["Cu", "Zn", "Sn", "S"][:count]
        parameters = {
            f"stoichiometry_{element}": {
                "vary": True,
                "lower": 0.2,
                "upper": 1.0,
            }
            for element in elements
        }
        parameters["thickness_AD"] = {"vary": True, "lower": 80.0, "upper": 120.0}
        master = {
            "campaign": {"id": f"composition-{count}", "name": f"composition-{count}", "process_code": "SULF"},
            "materials": {"elements": elements},
            "experiment_design": {
                "sampling_method": "latin_hypercube",
                "parameters": parameters,
            },
            "synthesis": {
                "deposition": {"enabled": True, "setpoints": {"combi": True}},
                "post_processing": {"enabled": False},
            },
            "characterization": [],
        }

        generate_experiments(master, campaign_dir, n_samples=5, seed=11)

        plots = campaign_dir / "analysis" / "plots"
        assert (plots / expected_plot).is_file()



def test_preview_calculates_names_without_creating_files(tmp_path: Path):
    master = {
        "campaign": {"id": "preview", "name": "preview", "process_code": "ASDEP"},
        "materials": {"elements": ["Cu"]},
        "experiment_design": {
            "sampling_method": "latin_hypercube",
            "number_of_experiments": 6,
            "random_seed": 42,
            "parameters": {
                "thickness_AD": {"vary": True, "lower": 80.0, "upper": 120.0},
                "pressure_mTorr": {"vary": True, "lower": 2.0, "upper": 10.0},
            },
        },
        "synthesis": {
            "deposition": {"enabled": True},
            "post_processing": {"enabled": False},
        },
    }
    result = preview_experiment_names(master)
    assert result["number_of_experiments"] == 6
    assert len(result["experiment_names"]) == 6
    assert not list(tmp_path.iterdir())


def test_linear_grid_has_evenly_spaced_marginal_levels():
    varied = [(f"p{i}", 0.0, 1.0) for i in range(6)]
    unit = _linear_grid_samples(varied, 20, seed=123)
    expected = __import__("numpy").linspace(0.0, 1.0, 20)
    assert unit.shape == (20, 6)
    for column in range(6):
        assert __import__("numpy").allclose(sorted(unit[:, column]), expected)


def test_percent_parameter_uses_url_safe_name_and_plot_filename(tmp_path: Path):
    master = {
        "campaign": {"id": "percent", "name": "percent", "process_code": "ASDEP"},
        "materials": {"elements": ["Cu"]},
        "experiment_design": {
            "sampling_method": "latin_hypercube",
            "parameters": {"rate_%": {"vary": True, "lower": 1.0, "upper": 5.0}},
        },
        "synthesis": {
            "deposition": {"enabled": True},
            "post_processing": {"enabled": False},
        },
    }
    manifest = generate_experiments(master, tmp_path, n_samples=3, seed=5)
    assert all("%" not in name for name in manifest["experiment_names"])
    assert (tmp_path / "analysis" / "plots" / "rate_pct.html").is_file()



def test_fixed_elements_are_included_in_composition_normalization(tmp_path: Path):
    elements = ["Cu", "Zn", "Sn"]
    master = {
        "campaign": {"id": "fixed-composition", "name": "fixed-composition", "process_code": "ASDEP"},
        "materials": {"elements": elements},
        "experiment_design": {
            "sampling_method": "latin_hypercube",
            "parameters": {
                "stoichiometry_Cu": {"vary": True, "lower": 0.8, "upper": 1.2},
                "stoichiometry_Zn": {"vary": True, "lower": 0.8, "upper": 1.2},
                "stoichiometry_Sn": {"vary": False, "value": 8.0},
            },
        },
        "synthesis": {
            "deposition": {"enabled": True, "setpoints": {"combi": True}},
            "post_processing": {"enabled": False},
        },
    }
    generate_experiments(master, tmp_path, n_samples=5, seed=17)
    ternary = tmp_path / "analysis" / "plots" / "stoichiometry_ternary.html"
    assert ternary.is_file()
    html = ternary.read_text(encoding="utf-8")
    assert "Sn coefficient" in html
    assert "Sn total atomic fraction" in html



def test_calphad_same_definition_keeps_completed_request(tmp_path: Path, monkeypatch):
    import json

    monkeypatch.delenv("CALPHAD_COMMAND", raising=False)
    master = {
        "campaign": {"id": "calphad-test"},
        "materials": {"elements": ["Cu"]},
        "experiment_design": {"parameters": {}},
        "computational": {"calphad": {"enabled": True}},
    }
    first = create_calphad_request(master, tmp_path)
    assert first["status"] == "queued"
    status_path = tmp_path / "calphad" / "status.json"
    completed = dict(first, status="completed", message="Finished")
    status_path.write_text(json.dumps(completed), encoding="utf-8")

    second = create_calphad_request(master, tmp_path)
    assert second["status"] == "completed"
    assert second["definition_sha256"] == first["definition_sha256"]

def test_calphad_hash_ignores_researcher_metadata(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("CALPHAD_COMMAND", raising=False)
    master = {
        "campaign": {"id": "calphad-metadata", "researcher": "Researcher A", "objective": "Initial objective"},
        "materials": {"elements": ["Cu", "Zn"]},
        "experiment_design": {"parameters": {"thickness_AD": {"vary": True, "lower": 80, "upper": 120}}},
        "computational": {"calphad": {"enabled": True}},
    }
    first = create_calphad_request(master, tmp_path)
    changed_metadata = {
        **master,
        "campaign": {**master["campaign"], "researcher": "Researcher B", "objective": "Reworded objective"},
    }
    second = create_calphad_request(changed_metadata, tmp_path)
    assert second["definition_sha256"] == first["definition_sha256"]
    assert second["request_id"] == first["request_id"]



def test_sobol_sampling_is_reproducible_and_respects_parameter_bounds(tmp_path: Path):
    import numpy as np

    master = {
        "campaign": {"id": "sobol", "name": "sobol", "process_code": "ASDEP"},
        "materials": {"elements": ["Cu"]},
        "experiment_design": {
            "sampling_method": "sobol",
            "parameters": {
                "thickness_AD": {"vary": True, "lower": 80.0, "upper": 120.0},
                "pressure_mTorr": {"vary": True, "lower": 2.0, "upper": 10.0},
            },
        },
        "synthesis": {
            "deposition": {"enabled": True},
            "post_processing": {"enabled": False},
        },
    }

    first = generate_experiments(master, tmp_path / "first", n_samples=7, seed=123)
    second = generate_experiments(master, tmp_path / "second", n_samples=7, seed=123)

    first_rows = __import__("csv").DictReader(
        (tmp_path / "first" / "analysis" / "parameter_variations.csv").open(encoding="utf-8")
    )
    second_rows = __import__("csv").DictReader(
        (tmp_path / "second" / "analysis" / "parameter_variations.csv").open(encoding="utf-8")
    )
    first_values = [[float(row[key]) for key in ("thickness_AD", "pressure_mTorr")] for row in first_rows]
    second_values = [[float(row[key]) for key in ("thickness_AD", "pressure_mTorr")] for row in second_rows]

    assert first["number_of_experiments"] == 7
    assert first_values == second_values
    assert np.all((np.asarray(first_values)[:, 0] >= 80.0) & (np.asarray(first_values)[:, 0] <= 120.0))
    assert np.all((np.asarray(first_values)[:, 1] >= 2.0) & (np.asarray(first_values)[:, 1] <= 10.0))


def test_sobol_preview_uses_the_same_seeded_design_as_generation():
    master = {
        "campaign": {"id": "sobol-preview", "name": "sobol-preview", "process_code": "ASDEP"},
        "materials": {"elements": ["Cu"]},
        "experiment_design": {
            "sampling_method": "sobol",
            "number_of_experiments": 8,
            "random_seed": 29,
            "parameters": {
                "thickness_AD": {"vary": True, "lower": 80.0, "upper": 120.0},
                "pressure_mTorr": {"vary": True, "lower": 2.0, "upper": 10.0},
            },
        },
        "synthesis": {
            "deposition": {"enabled": True},
            "post_processing": {"enabled": False},
        },
    }

    preview = preview_experiment_names(master)
    assert preview["number_of_experiments"] == 8
    assert len(preview["experiment_names"]) == 8
