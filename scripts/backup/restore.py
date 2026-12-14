"""
TelecomPulse Morocco — Verified Restore Script (Lot 5.3).

Restores a verified backup archive into:
  - an isolated directory (--target-dir <temp_path>), OR
  - the production workspace (--production), ONLY after explicit confirmation.

Refuses to overwrite production data without explicit confirmation.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sqlite3
import sys
import tarfile
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from backup import PROJECT_ROOT, sha256_file, verify_archive

CONFIRM_TOKEN = "RESTAURER-PRODUCTION"


def _resolve_archive(backup_arg: str, backups_dir: Path) -> Path:
    p = Path(backup_arg)
    if p.exists():
        return p.resolve()
    candidate = backups_dir / (backup_arg if backup_arg.endswith(".tar.gz") else f"{backup_arg}.tar.gz")
    if candidate.exists():
        return candidate.resolve()
    raise FileNotFoundError(f"Sauvegarde introuvable : {backup_arg}")


def _verify_restored_state(target_dir: Path) -> dict:
    db_path = target_dir / "mlruns" / "mlflow.db"
    if not db_path.exists():
        raise FileNotFoundError(f"Base SQLite restaurée absente : {db_path}")

    conn = sqlite3.connect(f"file:{db_path.resolve().as_posix()}?mode=ro", uri=True)
    try:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        mvs = conn.execute(
            """
            SELECT mv.name, mv.version, mv.source
            FROM model_versions mv
            INNER JOIN (
                SELECT name, MAX(version) AS max_v FROM model_versions GROUP BY name
            ) latest ON mv.name = latest.name AND mv.version = latest.max_v
            ORDER BY mv.name
            """
        ).fetchall()
    finally:
        conn.close()

    if integrity != "ok":
        raise RuntimeError(f"Intégrité SQLite restaurée en échec : {integrity}")

    missing_artifacts: list[str] = []
    for name, ver, source in mvs:
        src_norm = (source or "").replace("\\", "/")
        idx = src_norm.find("mlruns/")
        rel = src_norm[idx + len("mlruns/"):] if idx != -1 else ""
        art_dir = target_dir / "mlruns" / rel
        if not ((art_dir / "MLmodel").exists() and (art_dir / "model.pkl").exists()):
            missing_artifacts.append(f"{name} v{ver}")

    if missing_artifacts:
        raise RuntimeError(f"Artefacts manquants après restauration : {missing_artifacts}")

    return {
        "sqlite_integrity_check": integrity,
        "registered_models_count": len(mvs),
        "missing_artifacts": missing_artifacts,
        "data_reports_present": (target_dir / "data" / "reports" / "audit_report.json").exists(),
        "explanations_count": len(list((target_dir / "data" / "reports" / "explanations").glob("*_explanation.json"))),
    }


def restore_backup(
    archive_path: Path,
    target_dir: Path,
    is_production: bool = False,
    confirm_token: str | None = None,
) -> dict:
    resolved_target = target_dir.resolve()
    resolved_root = PROJECT_ROOT.resolve()
    protected_paths = [resolved_root / d for d in ("mlruns", "mlartifacts", "data")]
    touches_production = (
        resolved_target == resolved_root
        or any(resolved_target == p or p in resolved_target.parents for p in protected_paths)
    )

    if touches_production and not is_production:
        raise PermissionError(
            "Protection active : utilisez --production et une confirmation explicite pour restaurer sur le répertoire de production."
        )

    if is_production:
        if confirm_token != CONFIRM_TOKEN:
            if not sys.stdin.isatty():
                raise PermissionError(
                    f"Confirmation explicite requise pour la restauration en production (--confirm {CONFIRM_TOKEN})."
                )
            typed = input(
                f"ATTENTION : restauration en PRODUCTION sur {resolved_root}.\n"
                f"Tapez exactement '{CONFIRM_TOKEN}' pour confirmer : "
            ).strip()
            if typed != CONFIRM_TOKEN:
                raise PermissionError("Restauration en production annulée (confirmation invalide).")

    # Verify archive SHA-256 and integrity before touching target
    sha_sidecar = Path(str(archive_path).replace(".tar.gz", ".sha256"))
    expected_sha = sha_sidecar.read_text(encoding="utf-8").split()[0] if sha_sidecar.exists() else None
    pre_check = verify_archive(archive_path, expected_sha256=expected_sha)

    with tempfile.TemporaryDirectory(prefix="tp_extract_") as tmp:
        tmp_path = Path(tmp)
        with tarfile.open(archive_path, "r:gz") as tf:
            tf.extractall(path=tmp_path, filter="data")

        resolved_target.mkdir(parents=True, exist_ok=True)
        for folder in ("mlruns", "mlartifacts", "data"):
            src_sub = tmp_path / folder
            dst_sub = resolved_target / folder
            if src_sub.exists():
                if dst_sub.exists():
                    shutil.rmtree(dst_sub)
                shutil.copytree(src_sub, dst_sub)

        # Transactional SQLite restore pass to ensure clean DB file
        staged_db = tmp_path / "mlruns" / "mlflow.db"
        target_db = resolved_target / "mlruns" / "mlflow.db"
        if staged_db.exists():
            src_c = sqlite3.connect(str(staged_db))
            dst_c = sqlite3.connect(str(target_db))
            try:
                src_c.backup(dst_c)
                dst_c.commit()
            finally:
                dst_c.close()
                src_c.close()

    post_check = _verify_restored_state(resolved_target)
    return {
        "status": "RESTORED",
        "archive": archive_path.name,
        "target_dir": str(resolved_target),
        "production_mode": is_production,
        "archive_verification": pre_check,
        "post_restore_verification": post_check,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="TelecomPulse Morocco — Restore CLI")
    parser.add_argument("--backup", required=True, help="Chemin ou ID de l'archive (.tar.gz)")
    parser.add_argument("--backups-dir", type=Path, default=PROJECT_ROOT / "backups", help="Dossier des sauvegardes")
    parser.add_argument("--target-dir", type=Path, default=None, help="Répertoire isolé de destination")
    parser.add_argument("--production", action="store_true", help="Restaurer sur le répertoire de production")
    parser.add_argument("--confirm", default=None, help=f"Jeton de confirmation explicite ({CONFIRM_TOKEN})")
    args = parser.parse_args()

    if not args.production and args.target_dir is None:
        parser.error("Spécifiez --target-dir <dossier_isolé> ou --production.")

    target = PROJECT_ROOT if args.production else args.target_dir
    archive = _resolve_archive(args.backup, args.backups_dir)

    result = restore_backup(
        archive_path=archive,
        target_dir=target,
        is_production=args.production,
        confirm_token=args.confirm,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
