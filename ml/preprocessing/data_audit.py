"""
TelecomPulse Morocco — Data Audit Module
Phase 1: Comprehensive audit of all ANRT datasets.

Reads every XLSX, inspects every sheet, and produces a structured
audit report. No data is modified; raw files are read-only.
"""

import os
import json
import hashlib
import datetime
from pathlib import Path
from typing import Any

import pandas as pd
import numpy as np
from scipy import stats


# ── Configuration ────────────────────────────────────────────────────────────

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
REPORTS_DIR = PROJECT_ROOT / "data" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

DATASETS = {
    "plaintes": {
        "file": "plaintes.xlsx",
        "source_url": "https://data.gov.ma/data/dataset/plaintes-des-consommateurs-2019-2022",
        "producer": "ANRT",
        "description": "Plaintes des consommateurs 2019-2026",
    },
    "parc_internet": {
        "file": "parc_internet.xlsx",
        "source_url": "https://data.gov.ma/data/dataset/parc-de-l-internet-2006-2022",
        "producer": "ANRT",
        "description": "Parc de l'Internet 2006-2026",
    },
    "indicateurs_qos": {
        "file": "indicateurs_qos.xlsx",
        "source_url": "https://data.gov.ma/data/dataset/qualite-de-service-des-reseaux-mobiles-des-telecommunications",
        "producer": "ANRT",
        "description": "Qualité de service réseaux mobiles 2017-2025",
    },
    "parc_mobile": {
        "file": "parc_mobile.xlsx",
        "source_url": "https://data.gov.ma/data/dataset/parc-de-la-telephonie-mobile-2006-2022",
        "producer": "ANRT",
        "description": "Parc de la téléphonie mobile 2006-2026",
    },
    "portabilite_mobile": {
        "file": "portabilite_mobile.xlsx",
        "source_url": "https://data.gov.ma/data/dataset/portabilites-des-numeros-mobiles-2016-2022",
        "producer": "ANRT",
        "description": "Portabilité des numéros mobiles 2016-2026",
    },
    "trafic_voix_sms": {
        "file": "trafic_voix_sms.xlsx",
        "source_url": "https://data.gov.ma/data/dataset/trafic-sortant-de-la-voix-et-des-sms-2006-2022",
        "producer": "ANRT",
        "description": "Trafic sortant voix et SMS 2006-2026",
    },
    "usage_moyen": {
        "file": "usage_moyen.xlsx",
        "source_url": "https://data.gov.ma/data/dataset/usage-moyen-mensuel-sortant-de-la-telephonie-2010-2022",
        "producer": "ANRT",
        "description": "Usage moyen mensuel sortant 2010-2026",
    },
    "arpm_facture": {
        "file": "arpm_facture.xlsx",
        "source_url": "https://data.gov.ma/data/dataset/revenu-moyen-par-minute-de-communication-arpm-facture-internet-2010-2022",
        "producer": "ANRT",
        "description": "ARPM et facture Internet 2010-2022",
    },
    "telephonie_fixe": {
        "file": "telephonie_fixe.xlsx",
        "source_url": "https://data.gov.ma/data/dataset/parc-de-la-telephonie-fixe-2006-2022",
        "producer": "ANRT",
        "description": "Parc de la téléphonie fixe 2006-2026",
    },
}


# ── Helpers ───────────────────────────────────────────────────────────────────

def file_hash(path: Path) -> str:
    """SHA-256 hash of file for provenance tracking."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def detect_outliers_iqr(series: pd.Series) -> dict:
    """IQR-based outlier detection on a numeric series."""
    s = series.dropna()
    if len(s) < 4:
        return {"method": "iqr", "count": 0, "pct": 0.0, "bounds": None}
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    outliers = s[(s < lo) | (s > hi)]
    return {
        "method": "iqr",
        "count": int(len(outliers)),
        "pct": round(len(outliers) / len(s) * 100, 2),
        "lower_bound": round(float(lo), 4),
        "upper_bound": round(float(hi), 4),
        "values": outliers.tolist()[:10],  # cap at 10 for readability
    }


def safe_val(v: Any) -> Any:
    """Convert numpy types to Python natives for JSON serialisation."""
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return None if np.isnan(v) else float(v)
    if isinstance(v, (np.ndarray,)):
        return v.tolist()
    if isinstance(v, pd.Timestamp):
        return str(v)
    if isinstance(v, float) and np.isnan(v):
        return None
    return v


def audit_column(col: pd.Series) -> dict:
    """Detailed audit of a single column."""
    total = len(col)
    missing = int(col.isna().sum())
    unique = int(col.nunique(dropna=True))
    dtype = str(col.dtype)

    result = {
        "dtype": dtype,
        "total_values": total,
        "missing": missing,
        "missing_pct": round(missing / total * 100, 2) if total else 0,
        "unique": unique,
        "unique_pct": round(unique / total * 100, 2) if total else 0,
        "sample_values": [safe_val(v) for v in col.dropna().head(5).tolist()],
    }

    if pd.api.types.is_numeric_dtype(col):
        s = col.dropna()
        if len(s) > 0:
            result.update({
                "min": safe_val(s.min()),
                "max": safe_val(s.max()),
                "mean": safe_val(s.mean()),
                "median": safe_val(s.median()),
                "std": safe_val(s.std()),
            })
            if len(s) >= 4:
                result["outliers"] = detect_outliers_iqr(s)

    elif pd.api.types.is_datetime64_any_dtype(col):
        s = col.dropna()
        if len(s) > 0:
            result.update({
                "min_date": str(s.min()),
                "max_date": str(s.max()),
                "date_range_days": int((s.max() - s.min()).days),
            })

    return result


def audit_sheet(df: pd.DataFrame, sheet_name: str) -> dict:
    """Full audit of a single DataFrame (sheet)."""
    n_rows, n_cols = df.shape
    duplicates = int(df.duplicated().sum())

    # Try to detect time/date columns
    date_columns = []
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            date_columns.append(str(col))
        elif df[col].dtype == object:
            # Try parsing as date
            sample = df[col].dropna().head(10)
            parsed = pd.to_datetime(sample, errors="coerce")
            if parsed.notna().sum() >= len(sample) * 0.7:
                date_columns.append(str(col))

    # Detect numeric columns
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    # Try to detect period/year columns
    year_cols = [c for c in df.columns if any(kw in str(c).lower() for kw in
                 ["année", "annee", "year", "an", "trimestre", "quarter", "période", "periode", "date"])]

    # Period range from year-like integer columns
    period_info = {}
    for col in df.columns:
        col_str = str(col)
        s = df[col].dropna()
        if pd.api.types.is_integer_dtype(df[col]) and len(s) > 0:
            mn, mx = int(s.min()), int(s.max())
            if 2000 <= mn <= 2030 or 2000 <= mx <= 2030:
                period_info[col_str] = {"min": mn, "max": mx}
        if pd.api.types.is_float_dtype(df[col]) and len(s) > 0:
            mn, mx = float(s.min()), float(s.max())
            if 2000 <= mn <= 2030 or 2000 <= mx <= 2030:
                period_info[col_str] = {"min": mn, "max": mx}

    # Correlations between numeric columns (Pearson)
    correlations = {}
    if len(numeric_cols) >= 2:
        try:
            corr_matrix = df[numeric_cols].corr()
            # Only keep strong correlations (|r| > 0.7) between different columns
            for c1 in numeric_cols:
                for c2 in numeric_cols:
                    if c1 < c2:
                        v = corr_matrix.loc[c1, c2]
                        if not np.isnan(v) and abs(v) > 0.7:
                            correlations[f"{c1} <-> {c2}"] = round(float(v), 3)
        except Exception:
            pass

    # Per-column audit
    columns_audit = {}
    for col in df.columns:
        columns_audit[str(col)] = audit_column(df[col])

    # Detect potential operator columns
    operator_cols = []
    operator_keywords = ["opérateur", "operateur", "operator", "iam", "maroc telecom",
                         "orange", "inwi", "méditel", "meditel", "wana"]
    for col in df.columns:
        col_lower = str(col).lower()
        if any(kw in col_lower for kw in operator_keywords):
            operator_cols.append(str(col))
        elif df[col].dtype == object:
            vals = df[col].dropna().str.lower().tolist()
            if any(any(kw in str(v) for kw in operator_keywords) for v in vals[:50]):
                operator_cols.append(str(col))

    return {
        "shape": {"rows": n_rows, "cols": n_cols},
        "duplicates": duplicates,
        "duplicate_pct": round(duplicates / n_rows * 100, 2) if n_rows else 0,
        "date_columns_detected": date_columns,
        "year_range_detected": period_info,
        "numeric_columns": [str(c) for c in numeric_cols],
        "potential_period_columns": year_cols,
        "operator_columns_detected": operator_cols,
        "strong_correlations": correlations,
        "columns": columns_audit,
    }


def audit_file(dataset_key: str, meta: dict) -> dict:
    """Audit a single XLSX file and return a structured report."""
    path = RAW_DIR / meta["file"]

    if not path.exists():
        return {
            "dataset_key": dataset_key,
            "status": "FILE_NOT_FOUND",
            "file": meta["file"],
        }

    file_size = path.stat().st_size
    sha256 = file_hash(path)

    # Read all sheets
    try:
        xl = pd.ExcelFile(path, engine="openpyxl")
    except Exception:
        try:
            xl = pd.ExcelFile(path, engine="xlrd")
        except Exception as e:
            return {
                "dataset_key": dataset_key,
                "status": "READ_ERROR",
                "error": str(e),
                "file": meta["file"],
            }

    sheet_names = xl.sheet_names
    sheets_audit = {}

    for sheet in sheet_names:
        try:
            # Try multiple header rows (some ANRT files have headers on row 2 or 3)
            best_df = None
            best_score = -1
            for header_row in [0, 1, 2, 3]:
                try:
                    df = pd.read_excel(
                        xl,
                        sheet_name=sheet,
                        header=header_row,
                        engine="openpyxl",
                    )
                    # Drop fully empty rows/cols
                    df = df.dropna(how="all").dropna(axis=1, how="all")
                    # Score: more non-null named columns = better header
                    named = sum(1 for c in df.columns if not str(c).startswith("Unnamed"))
                    if named > best_score:
                        best_score = named
                        best_df = df
                        best_header_row = header_row
                except Exception:
                    continue

            if best_df is None or best_df.empty:
                sheets_audit[sheet] = {"status": "EMPTY_OR_UNREADABLE"}
                continue

            audit = audit_sheet(best_df, sheet)
            audit["header_row_used"] = best_header_row
            audit["raw_column_names"] = [str(c) for c in best_df.columns.tolist()]
            sheets_audit[sheet] = audit

        except Exception as e:
            sheets_audit[sheet] = {"status": "SHEET_ERROR", "error": str(e)}

    return {
        "dataset_key": dataset_key,
        "status": "OK",
        "file": meta["file"],
        "source_url": meta["source_url"],
        "producer": meta["producer"],
        "description": meta["description"],
        "audit_date": datetime.datetime.now().isoformat(),
        "file_size_bytes": file_size,
        "sha256": sha256,
        "sheet_names": sheet_names,
        "total_sheets": len(sheet_names),
        "sheets": sheets_audit,
    }


# ── Main audit loop ───────────────────────────────────────────────────────────

def run_audit() -> dict:
    print("=" * 70)
    print("TelecomPulse Morocco — Data Audit")
    print(f"Started: {datetime.datetime.now().isoformat()}")
    print("=" * 70)

    full_report = {
        "project": "TelecomPulse Morocco",
        "audit_date": datetime.datetime.now().isoformat(),
        "raw_data_dir": RAW_DIR.relative_to(PROJECT_ROOT).as_posix(),
        "datasets": {},
    }

    for key, meta in DATASETS.items():
        print(f"\n[{key}] Auditing {meta['file']}...")
        result = audit_file(key, meta)
        full_report["datasets"][key] = result

        if result["status"] == "OK":
            for sheet, sdata in result["sheets"].items():
                if isinstance(sdata, dict) and "shape" in sdata:
                    rows = sdata["shape"]["rows"]
                    cols = sdata["shape"]["cols"]
                    dups = sdata.get("duplicates", 0)
                    print(f"  Sheet '{sheet}': {rows} rows × {cols} cols, {dups} duplicates")
        else:
            print(f"  Status: {result['status']}")

    # Save JSON report
    report_path = REPORTS_DIR / "audit_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(full_report, f, ensure_ascii=False, indent=2, default=str)

    print(f"\nAudit report saved: {report_path}")
    return full_report


if __name__ == "__main__":
    run_audit()
