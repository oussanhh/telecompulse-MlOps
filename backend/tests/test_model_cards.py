"""
Tests pour ml/explainability/model_card.py et validation des Model Cards générées.

Les tests de génération utilisent exclusivement des données synthétiques dans tmp_path
(sans lancer d'entraînement ni modifier les fichiers existants).
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.explainability import model_card

DOCS_DIR = PROJECT_ROOT / "docs"
EXPECTED_CARD_FILES = [
    "MODEL_CARD_parc_internet_h1.md",
    "MODEL_CARD_parc_internet_h2.md",
    "MODEL_CARD_parc_internet_h4.md",
    "MODEL_CARD_parc_internet_h8.md",
    "MODEL_CARD_parc_mobile_h1.md",
    "MODEL_CARD_parc_mobile_h2.md",
    "MODEL_CARD_parc_mobile_h4.md",
    "MODEL_CARD_parc_mobile_h8.md",
    "MODEL_CARD_plaintes_particuliers_h1.md",
    "MODEL_CARD_plaintes_particuliers_h2.md",
    "MODEL_CARD_plaintes_particuliers_h4.md",
]


class _FakeMlflowClient:
    def __init__(self, versions_map: dict):
        self._versions_map = versions_map

    def search_model_versions(self, filter_string: str):
        # filter_string format: "name='telecompulse-...'"
        name = filter_string.split("'", 2)[1]
        return self._versions_map.get(name, [])


def _setup_synthetic_card_env(tmp_path, monkeypatch, include_audit=True, include_splits=True, omit_r2=False):
    training_path = tmp_path / "training_report.json"
    audit_path = tmp_path / "audit_report.json"
    processed_dir = tmp_path / "processed"
    docs_dir = tmp_path / "docs"
    processed_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)

    test_metrics = {"mae": 1948.87, "rmse": 2162.39, "mape": 4.72, "smape": 4.59}
    if not omit_r2:
        test_metrics["r2"] = -1.1

    training_payload = {
        "parc_internet": {
            "h1": {
                "ridge": {
                    "val": {"mae": 842.5, "rmse": 901.39, "mape": 2.31, "smape": 2.28, "r2": 0.75},
                    "test": test_metrics,
                }
            }
        }
    }
    training_path.write_text(json.dumps(training_payload), encoding="utf-8")

    if include_audit:
        audit_payload = {
            "datasets": {
                "parc_internet": {
                    "file": "parc_internet.xlsx",
                    "source_url": "https://data.gov.ma/data/dataset/parc-de-l-internet",
                    "sha256": "196113aa5ef3add60000000000000000",
                    "sheets": {"Parc_Internet": {"shape": {"rows": 83, "cols": 18}}},
                }
            }
        }
        audit_path.write_text(json.dumps(audit_payload), encoding="utf-8")

    if include_splits:
        for split, period in [("train", "T1-2008"), ("val", "T1-2022"), ("test", "T1-2024")]:
            pd.DataFrame({"periode": [period, period], "target": [10.0, 12.0]}).to_csv(
                processed_dir / f"parc_internet_h1_{split}.csv", index=False
            )

    versions = {
        "telecompulse-parc_internet-h1": [
            SimpleNamespace(
                version="7",
                tags={"selected_model": "ridge", "selection_criterion": "val_mae_all_registerable"},
            )
        ]
    }

    monkeypatch.setattr(model_card, "TRACKING_URI", f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}")
    monkeypatch.setattr(model_card, "TRAINING_REPORT", training_path)
    monkeypatch.setattr(model_card, "AUDIT_REPORT", audit_path)
    monkeypatch.setattr(model_card, "PROCESSED_DIR", processed_dir)
    monkeypatch.setattr(model_card, "MODEL_CARDS_DIR", docs_dir)
    monkeypatch.setattr(model_card.mlflow, "set_tracking_uri", lambda uri: None)
    monkeypatch.setattr(
        model_card.mlflow,
        "MlflowClient",
        lambda tracking_uri=None: _FakeMlflowClient(versions),
    )
    return docs_dir


class TestModelCardGeneration:
    def test_build_and_render_complete_model_card(self, tmp_path, monkeypatch):
        _setup_synthetic_card_env(tmp_path, monkeypatch)
        card = model_card.build_model_card("parc_internet", 1)
        assert card is not None
        assert card["model_details"]["name"] == "telecompulse-parc_internet-h1"
        assert card["model_details"]["version"] == "7"
        assert card["model_details"]["selected_model"] == "ridge"
        assert card["metrics"]["validation"]["mae"] == 842.5
        assert card["training_data"]["provenance"]["file"] == "parc_internet.xlsx"

        md = model_card.write_markdown(card)
        for section in [
            "## 1. Détails du modèle",
            "## 2. Usage prévu",
            "## 3. Données d'entraînement",
            "## 4. Métriques",
            "## 5. Limites connues",
            "## 6. Considérations éthiques",
        ]:
            assert section in md
        assert "v7" in md
        assert "data.gov.ma" in md
        assert "pas des relations causales" in md
        assert "validation" in md and "test" in md

    def test_missing_optional_audit_splits_and_metric(self, tmp_path, monkeypatch):
        docs_dir = _setup_synthetic_card_env(
            tmp_path, monkeypatch, include_audit=False, include_splits=False, omit_r2=True
        )
        written = model_card.generate_all_model_cards()
        assert len(written) == 1
        md = (docs_dir / "MODEL_CARD_parc_internet_h1.md").read_text(encoding="utf-8")
        assert "## 4. Métriques" in md
        # Missing optional r2 renders cleanly as em-dash placeholder
        assert "| test | 1948.87 | 2162.39 | 4.72 | 4.59 | — |" in md

    def test_unregistered_target_returns_none(self, tmp_path, monkeypatch):
        _setup_synthetic_card_env(tmp_path, monkeypatch)
        assert model_card.build_model_card("parc_mobile", 4) is None


@pytest.mark.skipif(
    not (DOCS_DIR / "MODEL_CARD_parc_internet_h1.md").exists(),
    reason="Generated Model Cards not present in docs/",
)
class TestExistingModelCardsConsistency:
    @pytest.mark.parametrize("filename", EXPECTED_CARD_FILES)
    def test_generated_model_card_has_required_sections(self, filename):
        content = (DOCS_DIR / filename).read_text(encoding="utf-8")
        for header in [
            "## 1. Détails du modèle",
            "## 2. Usage prévu",
            "## 3. Données d'entraînement",
            "## 4. Métriques",
            "## 5. Limites connues",
            "## 6. Considérations éthiques",
        ]:
            assert header in content, f"{filename} missing {header}"
        assert "data.gov.ma" in content
        assert "VALIDATION uniquement" in content
        assert "pas des relations causales" in content
