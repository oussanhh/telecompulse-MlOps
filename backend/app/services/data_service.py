"""
TelecomPulse Morocco — Data service layer.

Provides read-only access to:
- Dataset inventory (from audit report)
- Processed data files
- Audit and training reports
- Explanation reports
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from app.core.config import settings

logger = logging.getLogger(__name__)


class DataService:
    """Read-only access to prepared data and reports."""

    def __init__(self) -> None:
        self.raw_dir = settings.raw_dir
        self.interim_dir = settings.interim_dir
        self.processed_dir = settings.processed_dir
        self.reports_dir = settings.reports_dir

    # ── Dataset inventory ───────────────────────────────────────────────

    def list_datasets(self) -> List[dict]:
        """Return dataset inventory from the audit report."""
        audit_path = self.reports_dir / "audit_report.json"
        if not audit_path.exists():
            return []

        try:
            with open(audit_path, encoding="utf-8") as f:
                audit = json.load(f)
            datasets = []
            for key, meta in audit.get("datasets", {}).items():
                if meta.get("status") != "OK":
                    continue
                sheets = meta.get("sheets", {})
                # Take the first sheet with shape info
                rows = 0
                cols = 0
                period_start = None
                period_end = None
                for sheet_name, sheet_data in sheets.items():
                    if isinstance(sheet_data, dict) and "shape" in sheet_data:
                        rows = sheet_data["shape"].get("rows", 0)
                        cols = sheet_data["shape"].get("cols", 0)
                        break
                datasets.append({
                    "key": key,
                    "file": meta.get("file", ""),
                    "source_url": meta.get("source_url", ""),
                    "producer": meta.get("producer", ""),
                    "description": meta.get("description", ""),
                    "status": meta.get("status", ""),
                    "rows": rows,
                    "columns": cols,
                    "period_start": period_start,
                    "period_end": period_end,
                })
            return datasets
        except Exception as exc:
            logger.warning("Failed to read audit report: %s", exc)
            return []

    # ── Processed data ──────────────────────────────────────────────────

    def get_processed_file(self, target: str, horizon: int, split: str) -> Optional[pd.DataFrame]:
        """Load a processed train/val/test CSV."""
        path = self.processed_dir / f"{target}_h{horizon}_{split}.csv"
        if not path.exists():
            return None
        try:
            return pd.read_csv(path)
        except Exception as exc:
            logger.warning("Failed to load %s: %s", path, exc)
            return None

    def list_processed_files(self) -> List[dict]:
        """List all processed split files."""
        files: List[dict] = []
        if not self.processed_dir.exists():
            return files
        for path in sorted(self.processed_dir.glob("*.csv")):
            parts = path.stem.split("_")
            # Expected: target_h{horizon}_{split}
            if len(parts) >= 3:
                files.append({
                    "file": path.name,
                    "target": parts[0],
                    "horizon": parts[1] if len(parts) > 2 else "",
                    "split": parts[-1],
                })
        return files

    # ── Reports ─────────────────────────────────────────────────────────

    def get_audit_report(self) -> Optional[dict]:
        path = self.reports_dir / "audit_report.json"
        if not path.exists():
            return None
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception as exc:
            logger.warning("Failed to read audit report: %s", exc)
            return None

    def get_training_report(self) -> Optional[dict]:
        path = self.reports_dir / "training_report.json"
        if not path.exists():
            return None
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception as exc:
            logger.warning("Failed to read training report: %s", exc)
            return None

    def get_pipeline_summary(self) -> Optional[dict]:
        path = self.reports_dir / "pipeline_summary.json"
        if not path.exists():
            return None
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception as exc:
            logger.warning("Failed to read pipeline summary: %s", exc)
            return None

    # ── Historical indicator series ─────────────────────────────────────

    # Main indicator per dataset, exposed via /indicators
    INDICATOR_COLUMNS = {
        "plaintes": {
            "plaintes_particuliers": "Plaintes — Particuliers",
            "plaintes_entreprises": "Plaintes — Entreprises/Professionnels",
            "plaintes_qualite_service": "Plaintes — Qualité de service",
            "plaintes_facturation": "Plaintes — Facturation",
            "plaintes_contractuel": "Plaintes — Contractuel",
        },
        "parc_internet": {
            "parc_internet_global": "Parc Internet global (milliers)",
            "adsl_global": "ADSL global (milliers)",
            "mobile_internet_global": "Internet mobile global (milliers)",
            "taux_penetration_internet": "Taux de pénétration Internet",
        },
        "parc_mobile": {
            "parc_mobile_global": "Parc mobile global (milliers)",
            "prepaye_global": "Prépayé global (milliers)",
            "postpaye_global": "Postpayé global (milliers)",
            "taux_penetration_mobile": "Taux de pénétration mobile",
        },
        "telephonie_fixe": {
            "fixe_global": "Parc fixe global (milliers)",
            "taux_penetration_fixe": "Taux de pénétration fixe",
        },
        "trafic_voix_sms": {
            "trafic_voix_mobile": "Trafic voix mobile (millions min)",
            "trafic_sms": "Trafic SMS (millions)",
        },
        "portabilite_mobile": {
            "flux_portabilite": "Flux de portabilité",
        },
        "usage_moyen": {
            "usage_mobile_global": "Usage mobile (min/mois)",
        },
        "arpm_facture": {
            "arpm_mobile": "ARPM mobile (DH HT)",
            "facture_internet_moyenne": "Facture Internet (DH HT)",
        },
    }

    def get_indicator_series(self, dataset: str) -> Optional[dict]:
        """
        Return the historical quarterly series of a dataset's main
        indicators, from the interim tidy CSV.
        """
        cols = self.INDICATOR_COLUMNS.get(dataset)
        if cols is None:
            return None
        path = self.interim_dir / f"{dataset}_tidy.csv"
        if not path.exists():
            return None
        try:
            df = pd.read_csv(path)
        except Exception as exc:
            logger.warning("Failed to load %s: %s", path, exc)
            return None

        keep = [c for c in cols if c in df.columns]
        if not keep:
            return None

        series = df[["periode"] + keep].dropna(subset=keep, how="all")
        return {
            "dataset": dataset,
            "period_start": series["periode"].iloc[0],
            "period_end": series["periode"].iloc[-1],
            "n_points": len(series),
            "indicators": [
                {
                    "key": c,
                    "label": cols[c],
                    "values": [
                        {"periode": r["periode"],
                         "valeur": None if pd.isna(r[c]) else float(r[c])}
                        for _, r in series.iterrows()
                    ],
                }
                for c in keep
            ],
        }

    def list_indicator_datasets(self) -> list[dict]:
        return [
            {"dataset": ds, "indicators": list(cols.keys())}
            for ds, cols in self.INDICATOR_COLUMNS.items()
        ]

    # ── QoS (descriptive only) ─────────────────────────────────────────

    def get_qos(self) -> Optional[dict]:
        """Annual QoS indicators — descriptive use only (9 observations)."""
        path = self.interim_dir / "indicateurs_qos_tidy.csv"
        if not path.exists():
            return None
        try:
            df = pd.read_csv(path)
        except Exception as exc:
            logger.warning("Failed to load QoS: %s", exc)
            return None

        indicators = []
        label_map = {
            "taux_reussite_voix_national": "Taux de réussite des appels — campagne nationale (%)",
            "taux_reussite_voix_evenement": "Taux de réussite des appels — campagnes événementielles (%)",
            "debit_download_national": "Débit moyen Download — campagne nationale (Mb/s)",
            "debit_download_evenement": "Débit moyen Download — campagnes événementielles (Mb/s)",
            "debit_upload_national": "Débit moyen Upload — campagne nationale (Mb/s)",
            "debit_upload_evenement": "Débit moyen Upload — campagnes événementielles (Mb/s)",
            "latence_nationale": "Latence moyenne (ms)",
            "latence_evenement": "Latence moyenne — campagnes événementielles (ms)",
        }
        for col, label in label_map.items():
            if col not in df.columns:
                continue
            values = [
                {"annee": int(r["annee_qos"]),
                 "valeur": None if pd.isna(r[col]) else float(r[col])}
                for _, r in df.iterrows()
            ]
            indicators.append({"key": col, "label": label, "values": values})

        return {
            "granularity": "annuelle",
            "period": "2017-2025",
            "n_observations": len(df),
            "usage": "descriptif uniquement — aucun modèle prédictif sur QoS (9 points)",
            "indicators": indicators,
        }

    # ── Explanations ────────────────────────────────────────────────────

    def get_explanation(self, target: str, horizon: int) -> Optional[dict]:
        path = self.reports_dir / "explanations" / f"{target}_h{horizon}_explanation.json"
        if not path.exists():
            return None
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception as exc:
            logger.warning("Failed to read explanation %s h%d: %s", target, horizon, exc)
            return None
