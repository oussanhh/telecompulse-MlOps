"""
Tests isolés pour scripts/backup/backup.py et scripts/backup/restore.py.

Tous les tests utilisent exclusivement tmp_path (jamais les vrais dossiers
mlruns/, data/ ou backups/ du projet).
"""

import json
import sqlite3
import sys
import tarfile
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKUP_SCRIPTS_DIR = PROJECT_ROOT / "scripts" / "backup"
if str(BACKUP_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(BACKUP_SCRIPTS_DIR))

import backup as backup_mod
import restore as restore_mod


def _build_synthetic_project(root: Path) -> Path:
    """Create a self-contained synthetic project tree in tmp_path."""
    mlruns = root / "mlruns"
    art_dir = mlruns / "1" / "run_01" / "artifacts" / "model"
    art_dir.mkdir(parents=True, exist_ok=True)
    (art_dir / "MLmodel").write_text("artifact_path: model\n", encoding="utf-8")
    (art_dir / "model.pkl").write_bytes(b"synthetic-model-bytes")

    db_path = mlruns / "mlflow.db"
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("CREATE TABLE registered_models (name TEXT PRIMARY KEY)")
        conn.execute(
            "CREATE TABLE model_versions (name TEXT, version INTEGER, source TEXT)"
        )
        for idx in range(11):
            mname = f"telecompulse-synthetic-{idx}"
            conn.execute("INSERT INTO registered_models VALUES (?)", (mname,))
            conn.execute(
                "INSERT INTO model_versions VALUES (?, ?, ?)",
                (mname, 1, "file:C:/fake/mlruns/1/run_01/artifacts/model"),
            )
        conn.commit()
    finally:
        conn.close()

    (root / "mlartifacts").mkdir(parents=True, exist_ok=True)
    (root / "data" / "raw").mkdir(parents=True, exist_ok=True)
    (root / "data" / "processed").mkdir(parents=True, exist_ok=True)
    (root / "data" / "reports" / "explanations").mkdir(parents=True, exist_ok=True)
    (root / "data" / "raw" / "sample.xlsx").write_bytes(b"xlsx-placeholder")
    (root / "data" / "processed" / "sample.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    (root / "data" / "reports" / "audit_report.json").write_text('{"ok": true}', encoding="utf-8")
    (root / "data" / "reports" / "explanations" / "parc_internet_h1_explanation.json").write_text(
        '{"target": "parc_internet"}', encoding="utf-8"
    )

    (root / "params.yaml").write_text("data:\n  raw_dir: data/raw\n", encoding="utf-8")
    (root / ".env.example").write_text("APP_ENV=development\n", encoding="utf-8")
    # Secret files that MUST NEVER be archived
    (root / ".env").write_text("DUMMY_TEST_TOKEN=never_archive\n", encoding="utf-8")
    (root / ".env.production").write_text("DUMMY_PROD_TOKEN=never_archive\n", encoding="utf-8")
    return root


@pytest.fixture()
def isolated_env(tmp_path, monkeypatch):
    proj = _build_synthetic_project(tmp_path / "proj")
    backups_dir = tmp_path / "backups"
    restore_dir = tmp_path / "restored"
    monkeypatch.setattr(backup_mod, "PROJECT_ROOT", proj)
    monkeypatch.setattr(restore_mod, "PROJECT_ROOT", proj)
    return proj, backups_dir, restore_dir


class TestBackupCreationAndVerification:
    def test_backup_creates_verified_archive_and_manifest(self, isolated_env):
        _, backups_dir, _ = isolated_env
        manifest = backup_mod.create_backup(backups_dir)

        archive = backups_dir / manifest["archive_file"]
        sidecar_manifest = backups_dir / f"{manifest['backup_id']}.manifest.json"
        sidecar_sha = backups_dir / f"{manifest['backup_id']}.sha256"

        assert archive.exists()
        assert sidecar_manifest.exists()
        assert sidecar_sha.exists()
        assert manifest["sqlite_integrity_check"] == "ok"
        assert manifest["registered_models_count"] == 11
        assert manifest["verification"]["status"] == "VERIFIED"

        stored_manifest = json.loads(sidecar_manifest.read_text(encoding="utf-8"))
        assert stored_manifest["archive_sha256"] == backup_mod.sha256_file(archive)
        assert sidecar_sha.read_text(encoding="utf-8").startswith(manifest["archive_sha256"])

    def test_archive_contains_expected_files_and_excludes_secrets(self, isolated_env):
        _, backups_dir, _ = isolated_env
        manifest = backup_mod.create_backup(backups_dir)
        archive = backups_dir / manifest["archive_file"]

        with tarfile.open(archive, "r:gz") as tf:
            names = tf.getnames()

        assert "mlruns/mlflow.db" in names
        assert "mlruns/1/run_01/artifacts/model/model.pkl" in names
        assert "data/raw/sample.xlsx" in names
        assert "data/processed/sample.csv" in names
        assert "data/reports/explanations/parc_internet_h1_explanation.json" in names
        assert "params.yaml" in names
        assert ".env.example" in names
        assert "backup_manifest.json" in names

        # Secrets must be strictly excluded
        assert ".env" not in names
        assert ".env.production" not in names
        assert manifest["secrets_excluded"] is True

    def test_verify_detects_corrupted_archive_sha_mismatch(self, isolated_env):
        _, backups_dir, _ = isolated_env
        manifest = backup_mod.create_backup(backups_dir)
        archive = backups_dir / manifest["archive_file"]

        # Corrupt the archive file on disk
        raw = bytearray(archive.read_bytes())
        raw[-1] ^= 0xFF
        archive.write_bytes(bytes(raw))

        with pytest.raises(ValueError, match="SHA-256 invalide"):
            backup_mod.verify_archive(archive, expected_sha256=manifest["archive_sha256"])

    def test_verify_rejects_archive_containing_env_secret(self, isolated_env, tmp_path):
        _, backups_dir, _ = isolated_env
        backups_dir.mkdir(parents=True, exist_ok=True)
        bad_archive = backups_dir / "bad.tar.gz"
        secret_file = tmp_path / ".env"
        secret_file.write_text("SECRET=leak\n", encoding="utf-8")

        with tarfile.open(bad_archive, "w:gz") as tf:
            tf.add(secret_file, arcname=".env")

        with pytest.raises(RuntimeError, match="fichier sensible"):
            backup_mod.verify_archive(bad_archive)


class TestIsolatedRestoreAndGuards:
    def test_restore_into_isolated_directory(self, isolated_env):
        _, backups_dir, restore_dir = isolated_env
        manifest = backup_mod.create_backup(backups_dir)
        archive = backups_dir / manifest["archive_file"]

        result = restore_mod.restore_backup(
            archive_path=archive,
            target_dir=restore_dir,
            is_production=False,
        )

        assert result["status"] == "RESTORED"
        assert result["post_restore_verification"]["sqlite_integrity_check"] == "ok"
        assert result["post_restore_verification"]["registered_models_count"] == 11
        assert result["post_restore_verification"]["missing_artifacts"] == []
        assert result["post_restore_verification"]["explanations_count"] == 1
        assert (restore_dir / "data" / "processed" / "sample.csv").exists()
        assert not (restore_dir / ".env").exists()

    def test_refuses_production_paths_without_explicit_confirmation(self, isolated_env):
        proj, backups_dir, _ = isolated_env
        manifest = backup_mod.create_backup(backups_dir)
        archive = backups_dir / manifest["archive_file"]

        # Refuses targeting project root or mlruns/ without --production
        with pytest.raises(PermissionError, match="Protection active"):
            restore_mod.restore_backup(archive, proj, is_production=False)

        with pytest.raises(PermissionError, match="Protection active"):
            restore_mod.restore_backup(archive, proj / "mlruns", is_production=False)

        # Refuses --production without exact confirmation token in non-TTY mode
        with pytest.raises(PermissionError, match="Confirmation explicite"):
            restore_mod.restore_backup(
                archive, proj, is_production=True, confirm_token="WRONG-TOKEN"
            )
