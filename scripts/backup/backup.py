"""
TelecomPulse Morocco — Transactional Backup Script (Lot 5.3).

Creates verified, manifest-tracked .tar.gz backups covering:
  - MLflow SQLite DB (via sqlite3.Connection.backup transactional API)
  - MLflow run & model registry artifacts (mlruns/, mlartifacts/)
  - ANRT raw, interim, processed data & SHAP/LIME reports (data/)
  - Non-secret configuration files (params.yaml, .env.example, docker-compose.yml,
    Dockerfiles, nginx.conf)

Security: NEVER archives .env or secret files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import sys
import tarfile
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BACKUP_DIR = PROJECT_ROOT / "backups"

NON_SECRET_CONFIG_FILES = [
    "params.yaml",
    ".env.example",
    "docker-compose.yml",
    "infrastructure/docker/Dockerfile.api",
    "frontend/web/Dockerfile",
    "frontend/web/nginx.conf",
]

FORBIDDEN_SECRET_NAMES = {".env", ".env.local", ".env.prod", ".env.production"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_forbidden_secret(rel_posix: str) -> bool:
    name = Path(rel_posix).name.lower()
    if name in FORBIDDEN_SECRET_NAMES:
        return True
    if name.startswith(".env.") and name != ".env.example":
        return True
    return False


def _backup_sqlite_transactional(src_db: Path, dst_db: Path) -> dict:
    """Use SQLite Online Backup API for a consistent transactional snapshot."""
    dst_db.parent.mkdir(parents=True, exist_ok=True)
    src_uri = f"file:{src_db.resolve().as_posix()}?mode=ro"
    src_conn = sqlite3.connect(src_uri, uri=True, timeout=30.0)
    dst_conn = sqlite3.connect(str(dst_db))
    try:
        src_conn.backup(dst_conn)
        dst_conn.commit()
        integrity = dst_conn.execute("PRAGMA integrity_check").fetchone()[0]
        models_count = dst_conn.execute("SELECT COUNT(*) FROM registered_models").fetchone()[0]
    finally:
        dst_conn.close()
        src_conn.close()
    return {
        "sqlite_integrity_check": integrity,
        "registered_models_count": models_count,
        "sqlite_sha256": sha256_file(dst_db),
        "sqlite_size_bytes": dst_db.stat().st_size,
    }


def _copy_tree_filtered(src_dir: Path, dst_dir: Path, exclude_names: set[str] | None = None) -> list[dict]:
    exclude_names = exclude_names or set()
    copied: list[dict] = []
    if not src_dir.exists():
        return copied
    for root, dirs, files in os.walk(src_dir):
        rel_root = Path(root).relative_to(PROJECT_ROOT)
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for fname in files:
            if fname in exclude_names:
                continue
            src_file = Path(root) / fname
            rel_posix = (rel_root / fname).as_posix()
            if _is_forbidden_secret(rel_posix):
                continue
            dst_file = dst_dir / rel_root / fname
            dst_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, dst_file)
            copied.append({"path": rel_posix, "size_bytes": dst_file.stat().st_size})
    return copied


def verify_archive(archive_path: Path, expected_sha256: str | None = None) -> dict:
    """Verify archive SHA-256, absence of .env secrets, manifest presence, and SQLite snapshot."""
    if not archive_path.exists():
        raise FileNotFoundError(f"Archive introuvable : {archive_path}")

    actual_sha = sha256_file(archive_path)
    if expected_sha256 and actual_sha.lower() != expected_sha256.lower():
        raise ValueError(f"SHA-256 invalide : attendu={expected_sha256}, obtenu={actual_sha}")

    with tarfile.open(archive_path, "r:gz") as tf:
        members = tf.getmembers()
        names = [m.name for m in members]
        for n in names:
            if _is_forbidden_secret(n):
                raise RuntimeError(f"ALERTE SÉCURITÉ : fichier sensible détecté dans l'archive : {n}")
        if "backup_manifest.json" not in names:
            raise ValueError("backup_manifest.json manquant dans l'archive")
        if "mlruns/mlflow.db" not in names:
            raise ValueError("mlruns/mlflow.db manquant dans l'archive")

        with tempfile.TemporaryDirectory(prefix="tp_verify_") as tmp:
            tmp_path = Path(tmp)
            tf.extract("mlruns/mlflow.db", path=tmp_path, filter="data")
            conn = sqlite3.connect(str(tmp_path / "mlruns" / "mlflow.db"))
            try:
                integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
                model_count = conn.execute("SELECT COUNT(*) FROM registered_models").fetchone()[0]
            finally:
                conn.close()

    if integrity != "ok":
        raise ValueError(f"PRAGMA integrity_check échoué sur l'archive : {integrity}")

    return {
        "status": "VERIFIED",
        "archive_sha256": actual_sha,
        "members_count": len(names),
        "sqlite_integrity_check": integrity,
        "registered_models_count": model_count,
        "secrets_excluded": True,
    }


def create_backup(output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    backup_id = f"tp-backup-{now.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
    archive_path = output_dir / f"{backup_id}.tar.gz"
    manifest_sidecar = output_dir / f"{backup_id}.manifest.json"
    sha_sidecar = output_dir / f"{backup_id}.sha256"

    src_db = PROJECT_ROOT / "mlruns" / "mlflow.db"
    if not src_db.exists():
        raise FileNotFoundError(f"Base SQLite introuvable : {src_db}")

    with tempfile.TemporaryDirectory(prefix="tp_stage_") as tmp:
        stage = Path(tmp)

        # 1. Transactional SQLite backup
        sqlite_info = _backup_sqlite_transactional(src_db, stage / "mlruns" / "mlflow.db")

        # 2. MLflow artifacts & Data & Non-secret configs
        items: list[dict] = [
            {"path": "mlruns/mlflow.db", "size_bytes": sqlite_info["sqlite_size_bytes"]}
        ]
        items.extend(
            _copy_tree_filtered(
                PROJECT_ROOT / "mlruns",
                stage,
                exclude_names={"mlflow.db", "mlflow.db-wal", "mlflow.db-shm", "mlflow.db-journal"},
            )
        )
        items.extend(_copy_tree_filtered(PROJECT_ROOT / "mlartifacts", stage))
        items.extend(_copy_tree_filtered(PROJECT_ROOT / "data", stage))

        for rel_cfg in NON_SECRET_CONFIG_FILES:
            src_cfg = PROJECT_ROOT / rel_cfg
            if src_cfg.exists():
                dst_cfg = stage / rel_cfg
                dst_cfg.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_cfg, dst_cfg)
                items.append({"path": rel_cfg, "size_bytes": dst_cfg.stat().st_size})

        # Double-check no .env leaked into staging
        for item in items:
            if _is_forbidden_secret(item["path"]):
                raise RuntimeError(f"Refus d'archiver un fichier sensible : {item['path']}")

        # Summary by category
        categories = {
            "sqlite_mlflow_db": sum(1 for i in items if i["path"] == "mlruns/mlflow.db"),
            "mlflow_artifacts_files": sum(1 for i in items if i["path"].startswith("mlruns/") and i["path"] != "mlruns/mlflow.db"),
            "mlartifacts_files": sum(1 for i in items if i["path"].startswith("mlartifacts/")),
            "data_raw_files": sum(1 for i in items if i["path"].startswith("data/raw/")),
            "data_interim_files": sum(1 for i in items if i["path"].startswith("data/interim/")),
            "data_processed_files": sum(1 for i in items if i["path"].startswith("data/processed/")),
            "data_reports_explanations_files": sum(1 for i in items if i["path"].startswith("data/reports/")),
            "config_files": sum(1 for i in items if i["path"] in NON_SECRET_CONFIG_FILES),
        }

        manifest = {
            "backup_id": backup_id,
            "created_at_utc": now.isoformat(),
            "project": "TelecomPulse Morocco",
            "archive_file": archive_path.name,
            "sqlite_integrity_check": sqlite_info["sqlite_integrity_check"],
            "sqlite_sha256": sqlite_info["sqlite_sha256"],
            "registered_models_count": sqlite_info["registered_models_count"],
            "secrets_excluded": True,
            "categories": categories,
            "total_files": len(items),
            "total_uncompressed_bytes": sum(i["size_bytes"] for i in items),
            "items": [i["path"] for i in items],
        }

        manifest_in_stage = stage / "backup_manifest.json"
        manifest_in_stage.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

        with tarfile.open(archive_path, "w:gz") as tf:
            for root, _, files in os.walk(stage):
                for fname in sorted(files):
                    full = Path(root) / fname
                    arcname = full.relative_to(stage).as_posix()
                    tf.add(full, arcname=arcname)

    archive_sha = sha256_file(archive_path)
    verification = verify_archive(archive_path, expected_sha256=archive_sha)

    manifest["archive_size_bytes"] = archive_path.stat().st_size
    manifest["archive_sha256"] = archive_sha
    manifest["verification"] = verification

    manifest_sidecar.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    sha_sidecar.write_text(f"{archive_sha}  {archive_path.name}\n", encoding="utf-8")
    return manifest


def list_backups(output_dir: Path) -> list[dict]:
    if not output_dir.exists():
        return []
    entries: list[dict] = []
    for mpath in sorted(output_dir.glob("*.manifest.json"), reverse=True):
        try:
            data = json.loads(mpath.read_text(encoding="utf-8"))
            entries.append({
                "backup_id": data.get("backup_id"),
                "created_at_utc": data.get("created_at_utc"),
                "archive_file": data.get("archive_file"),
                "archive_size_mb": round(data.get("archive_size_bytes", 0) / (1024 * 1024), 2),
                "archive_sha256": data.get("archive_sha256"),
                "verification_status": data.get("verification", {}).get("status", "UNKNOWN"),
                "registered_models_count": data.get("registered_models_count"),
            })
        except Exception as exc:
            entries.append({"manifest": mpath.name, "error": str(exc)})
    return entries


def main() -> int:
    parser = argparse.ArgumentParser(description="TelecomPulse Morocco — Backup CLI")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_BACKUP_DIR, help="Dossier des archives")
    parser.add_argument("--list", action="store_true", help="Lister les sauvegardes existantes")
    parser.add_argument("--verify", type=Path, default=None, help="Vérifier une archive .tar.gz existante")
    args = parser.parse_args()

    if args.list:
        print(json.dumps(list_backups(args.output_dir), indent=2, ensure_ascii=False))
        return 0

    if args.verify is not None:
        sha_file = Path(str(args.verify).replace(".tar.gz", ".sha256"))
        expected = sha_file.read_text(encoding="utf-8").split()[0] if sha_file.exists() else None
        res = verify_archive(args.verify, expected_sha256=expected)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    manifest = create_backup(args.output_dir)
    # Print concise summary (without huge full item list)
    summary = {k: v for k, v in manifest.items() if k != "items"}
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
