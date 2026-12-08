"""
TelecomPulse Morocco — ANRT Excel parser.

Converts every ANRT transposed XLSX into a tidy DataFrame:
  - Row 0 = period label (T1-2006, T2-2006, ...)
  - Columns = indicator codes (renamed from their legends)

The ANRT format:
  Rows 0..N : code (A/B/C...) | full indicator name  — the legend
  Blank row(s)
  Header row: "Période (à fin)" | A | B | C | ...
  Data rows:  T1-2006           | v | v | v | ...

For QoS (annual): a different structure — years in col 0.
"""

import logging
from pathlib import Path

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


# ── Indicator registries ──────────────────────────────────────────────────────

INDICATOR_REGISTRY: dict[str, dict[str, str]] = {
    "plaintes": {
        "A": "plaintes_particuliers",
        "B": "plaintes_entreprises",
        "C": "plaintes_institutionnels",
        "D": "plaintes_qualite_service",
        "E": "plaintes_portabilite",
        "F": "plaintes_facturation",
        "G": "plaintes_contractuel",
    },
    "parc_internet": {
        "A": "adsl_maroc_telecom",
        "B": "adsl_orange",
        "C": "adsl_inwi",
        "D": "adsl_global",
        "E": "mobile_internet_maroc_telecom",
        "F": "mobile_internet_orange",
        "G": "mobile_internet_inwi",
        "H": "mobile_internet_global",
        "I": "haut_debit_mobile_maroc_telecom",
        "J": "haut_debit_mobile_global",
        "K": "tres_haut_debit_global",
        "L": "adsl_lignes_degroupees",
        "M": "adsl_liaisons_louees",
        "N": "adsl_global_total",
        "O": "mobile_data_maroc_telecom",
        "P": "mobile_data_inwi",
        "Q": "parc_internet_global",
        "R": "taux_penetration_internet",
    },
    "parc_mobile": {
        "A": "postpaye_maroc_telecom",
        "B": "postpaye_orange",
        "C": "postpaye_inwi",
        "D": "postpaye_global",
        "E": "prepaye_maroc_telecom",
        "F": "prepaye_orange",
        "G": "prepaye_inwi",
        "H": "prepaye_global",
        "I": "mobile_total_maroc_telecom",
        "J": "mobile_total_orange",
        "K": "mobile_total_inwi",
        "L": "parc_mobile_global",
        "M": "taux_penetration_mobile",
        "N": "population",
    },
    "portabilite_mobile": {
        "A": "flux_portabilite",
        "B": "portabilite_aboutie",
    },
    "trafic_voix_sms": {
        "A": "trafic_voix_mobile",
        "B": "trafic_voix_fixe",
        "C": "trafic_sms",
    },
    "usage_moyen": {
        "A": "usage_mobile_global",
        "B": "usage_mobile_prepaye",
        "C": "usage_mobile_postpaye",
        "D": "usage_fixe",
    },
    "arpm_facture": {
        "A": "arpm_mobile",
        "B": "facture_internet_moyenne",
    },
    "telephonie_fixe": {
        "N": "population",
        "O": "fixe_residentiel_maroc_telecom",
        "P": "fixe_residentiel_orange",
        "Q": "fixe_residentiel_inwi",
        "R": "fixe_residentiel_global",
        "S": "fixe_professionnel_maroc_telecom",
        "T": "fixe_professionnel_orange",
        "U": "fixe_professionnel_inwi",
        "V": "fixe_professionnel_global",
        "W": "fixe_total_maroc_telecom",
        "X": "fixe_total_orange",
        "Y": "fixe_total_inwi",
        "Z": "fixe_global",
        "AA": "taux_penetration_fixe",
    },
}


# ── Core parser ───────────────────────────────────────────────────────────────

def parse_anrt_file(filepath: Path, dataset_key: str) -> pd.DataFrame:
    """
    Parse an ANRT transposed XLSX and return a tidy DataFrame.

    Returns DataFrame with:
        - 'periode'  : str, e.g. "T1-2006"
        - 'annee'    : int
        - 'trimestre': int (1-4)
        - 'date'     : pd.Period (quarterly)
        - indicator columns named from INDICATOR_REGISTRY
    """
    if dataset_key == "indicateurs_qos":
        return _parse_qos(filepath)

    df_raw = pd.read_excel(filepath, sheet_name=0, header=None, engine="openpyxl")

    # Find "Période (à fin)" header row
    header_row_idx = None
    for i, row in df_raw.iterrows():
        v = str(row.iloc[0]).strip().lower()
        if "période" in v or "periode" in v:
            header_row_idx = i
            break

    if header_row_idx is None:
        raise ValueError(f"Cannot find period header in {filepath.name}")

    # Build code → column_index mapping from the header row
    header_row = df_raw.iloc[header_row_idx]
    code_to_col: dict[str, int] = {}
    for j in range(1, len(header_row)):
        code = str(header_row.iloc[j]).strip()
        if code and code != "nan":
            code_to_col[code] = j

    # Rename map from registry
    rename_map = INDICATOR_REGISTRY.get(dataset_key, {})

    # Data rows
    data_rows = df_raw.iloc[header_row_idx + 1:].reset_index(drop=True)
    data_rows = data_rows.dropna(how="all")

    records = []
    for _, row in data_rows.iterrows():
        periode = str(row.iloc[0]).strip()
        if not periode or periode.lower() == "nan":
            continue
        # Validate period format
        if not _is_valid_period(periode):
            continue

        rec: dict = {"periode": periode}
        for code, col_idx in code_to_col.items():
            col_name = rename_map.get(code, code.lower())
            val = row.iloc[col_idx] if col_idx < len(row) else np.nan
            # Coerce to numeric; non-numeric → NaN
            if isinstance(val, str):
                val_stripped = val.strip()
                if val_stripped.upper() in ("NM", "N/A", "-", ""):
                    val = np.nan
                else:
                    try:
                        val = float(val_stripped.replace(",", ".").replace(" ", ""))
                    except ValueError:
                        val = np.nan
            rec[col_name] = val
        records.append(rec)

    df = pd.DataFrame(records)
    df = _add_time_features(df)
    logger.info("Parsed %s: %d rows × %d cols", dataset_key, len(df), df.shape[1])
    return df


def _parse_qos(filepath: Path) -> pd.DataFrame:
    """Parse the annual QoS file."""
    df_raw = pd.read_excel(filepath, sheet_name=0, header=None, engine="openpyxl")

    # Indicator legend
    code_names = {
        "TR-CN": "taux_reussite_voix_national",
        "TR-CE": "taux_reussite_voix_evenement",
        "DD-CN": "debit_download_national",
        "DD-CE": "debit_download_evenement",
        "DU-CN": "debit_upload_national",
        "DU-CE": "debit_upload_evenement",
        "LM-CN": "latence_nationale",
        "LM-CE": "latence_evenement",
    }

    # Find year rows (integer values 2000-2030 in col 0)
    records = []
    code_order = list(code_names.keys())
    for i, row in df_raw.iterrows():
        v = str(row.iloc[0]).strip()
        try:
            year = int(float(v))
        except (ValueError, TypeError):
            continue
        if 2000 <= year <= 2030:
            rec: dict = {"annee_qos": year}
            for j, code in enumerate(code_order):
                col_name = code_names[code]
                val = row.iloc[j + 1] if j + 1 < len(row) else np.nan
                if isinstance(val, str) and val.strip().upper() in ("NM", "N/A", "-", ""):
                    val = np.nan
                try:
                    rec[col_name] = float(val) if not pd.isna(val) else np.nan
                except (ValueError, TypeError):
                    rec[col_name] = np.nan
            records.append(rec)

    df = pd.DataFrame(records)
    logger.info("Parsed QoS: %d annual rows", len(df))
    return df


def _is_valid_period(s: str) -> bool:
    """Check if string matches TQ-YYYY pattern."""
    parts = s.split("-")
    if len(parts) != 2:
        return False
    q_part, y_part = parts[0].strip(), parts[1].strip()
    if not q_part.startswith("T"):
        return False
    try:
        q = int(q_part[1:])
        y = int(y_part)
        return 1 <= q <= 4 and 2000 <= y <= 2030
    except ValueError:
        return False


def _add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add annee, trimestre, date columns from the 'periode' column."""
    if "periode" not in df.columns:
        return df

    def parse_period(s: str):
        parts = s.split("-")
        q = int(parts[0][1:])
        y = int(parts[1])
        return y, q

    years, quarters = zip(*df["periode"].apply(parse_period))
    df = df.copy()
    df["annee"] = list(years)
    df["trimestre"] = list(quarters)
    # Pandas Period for time-aware operations
    df["date"] = pd.PeriodIndex(
        [f"{y}Q{q}" for y, q in zip(years, quarters)], freq="Q"
    )
    # Numeric time index for regression (quarters since T1-2000)
    df["t"] = (df["annee"] - 2000) * 4 + df["trimestre"] - 1
    return df
