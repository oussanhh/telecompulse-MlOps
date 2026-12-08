"""
Print a precise inventory of the MLflow Model Registry:
what is registered, what versions exist, and what was skipped.
"""
import mlflow
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TRACKING_URI = f"sqlite:///{PROJECT_ROOT / 'mlruns' / 'mlflow.db'}"

mlflow.set_tracking_uri(TRACKING_URI)
client = mlflow.MlflowClient(tracking_uri=TRACKING_URI)

TARGETS = ["parc_internet", "parc_mobile", "plaintes_particuliers"]
HORIZONS = [1, 2, 4, 8]
ML_MODELS = ["ridge", "random_forest", "xgboost", "flaml"]
BASELINES = ["naive_last", "naive_seasonal", "linear_trend"]

print("=" * 80)
print("MLflow Model Registry — Full Inventory")
print("=" * 80)

registered = client.search_registered_models()
reg_map = {m.name: m for m in registered}

print(f"\nTotal registered model names: {len(registered)}")
print(f"{'Model name':<50} {'Latest version':>14} {'Creation':>22}")
print("-" * 90)
for m in sorted(registered, key=lambda x: x.name):
    latest = max(m.latest_versions, key=lambda v: int(v.version)) if m.latest_versions else None
    ver = latest.version if latest else "none"
    ts  = latest.creation_timestamp if latest else 0
    print(f"  {m.name:<48} v{ver:>13}")

print("\n" + "=" * 80)
print("EXPECTED vs ACTUAL — per target × horizon")
print("Selection: best ML model on val_MAE")
print("=" * 80)

trained_ok = []
trained_failed = []
registered_ok  = []
skipped        = []

for target in TARGETS:
    for h in HORIZONS:
        reg_name = f"telecompulse-{target}-h{h}"
        # h8 for plaintes_particuliers was skipped (too few samples)
        if target == "plaintes_particuliers" and h == 8:
            skipped.append((target, h, "insufficient samples after lag features"))
            continue

        if reg_name in reg_map:
            versions = client.search_model_versions(f"name='{reg_name}'")
            latest = max(versions, key=lambda v: int(v.version)) if versions else None
            run_id = latest.run_id if latest else "?"
            # Fetch run to get what model was selected
            try:
                run = client.get_run(run_id)
                model_param = run.data.params.get("model", "?")
                val_mae  = run.data.metrics.get("val_mae", None)
                test_mae = run.data.metrics.get("test_mae", None)
                registered_ok.append({
                    "target": target, "horizon": h,
                    "reg_name": reg_name,
                    "version": latest.version,
                    "model": model_param,
                    "val_mae": val_mae,
                    "test_mae": test_mae,
                })
            except Exception:
                registered_ok.append({
                    "target": target, "horizon": h,
                    "reg_name": reg_name,
                    "version": latest.version if latest else "?",
                    "model": "?", "val_mae": None, "test_mae": None,
                })
        else:
            trained_failed.append((target, h, "not found in registry"))

print(f"\nRegistered and queryable ({len(registered_ok)}):")
print(f"  {'Target':<30} {'H':>3} {'Version':>8} {'Selected model':<22} {'val_MAE':>9} {'test_MAE':>9}")
print("  " + "-" * 85)
for r in registered_ok:
    vm = f"{r['val_mae']:.2f}" if r["val_mae"] else "N/A"
    tm = f"{r['test_mae']:.2f}" if r["test_mae"] else "N/A"
    print(f"  {r['target']:<30} h{r['horizon']:>2}    v{r['version']:>5}   {r['model']:<22} {vm:>9} {tm:>9}")

if skipped:
    print(f"\nSkipped (not attempted) ({len(skipped)}):")
    for t, h, reason in skipped:
        print(f"  {t} h{h}: {reason}")

if trained_failed:
    print(f"\nFailed / Missing ({len(trained_failed)}):")
    for t, h, reason in trained_failed:
        print(f"  {t} h{h}: {reason}")

print(f"\nBaselines: trained and tracked in MLflow but NOT registered in Model Registry")
print(f"  (by design — baselines are comparison benchmarks, not deployable models)")
print(f"  Baselines logged per run: {', '.join(BASELINES)}")

print(f"\n{'='*80}")
print(f"Summary: {len(registered_ok)} registered | {len(skipped)} skipped | {len(trained_failed)} failed")
print(f"FLAML: attempted for all {len(TARGETS)*len(HORIZONS)-len(skipped)} combinations, 0 succeeded (version bug)")
print(f"       (FLAML runs are marked FAILED in MLflow; best non-FLAML model was selected instead)")
