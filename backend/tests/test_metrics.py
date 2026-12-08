"""
Tests for the evaluation metrics module.
All assertions use known values to verify correctness.
"""
import pytest
import numpy as np
from ml.evaluation.metrics import mae, rmse, mape, smape, r2, compute_all


class TestMAE:
    def test_zero_error(self):
        y = np.array([1.0, 2.0, 3.0])
        assert mae(y, y) == 0.0

    def test_known_value(self):
        y_true = np.array([10.0, 20.0, 30.0])
        y_pred = np.array([12.0, 18.0, 33.0])
        # errors: 2, 2, 3 -> mean = 7/3
        assert abs(mae(y_true, y_pred) - 7 / 3) < 1e-10

    def test_symmetry(self):
        a = np.array([1.0, 2.0, 3.0])
        b = np.array([2.0, 3.0, 4.0])
        assert mae(a, b) == mae(b, a)


class TestRMSE:
    def test_zero_error(self):
        y = np.array([5.0, 10.0])
        assert rmse(y, y) == 0.0

    def test_known_value(self):
        y_true = np.array([3.0, 4.0])
        y_pred = np.array([0.0, 0.0])
        # sqrt((9+16)/2) = sqrt(12.5)
        assert abs(rmse(y_true, y_pred) - np.sqrt(12.5)) < 1e-10

    def test_rmse_ge_mae(self):
        rng = np.random.default_rng(42)
        y_true = rng.uniform(0, 100, 50)
        y_pred = rng.uniform(0, 100, 50)
        assert rmse(y_true, y_pred) >= mae(y_true, y_pred)


class TestMAPE:
    def test_zero_error(self):
        y = np.array([10.0, 20.0, 30.0])
        assert mape(y, y) == 0.0

    def test_known_value(self):
        y_true = np.array([100.0, 200.0])
        y_pred = np.array([110.0, 190.0])
        # (10/100 + 10/200) / 2 * 100 = (0.10 + 0.05) / 2 * 100 = 7.5
        assert abs(mape(y_true, y_pred) - 7.5) < 1e-8

    def test_near_zero_returns_inf(self):
        y_true = np.array([0.0, 100.0])
        y_pred = np.array([1.0, 100.0])
        assert mape(y_true, y_pred) == float("inf")


class TestSMAPE:
    def test_zero_error(self):
        y = np.array([10.0, 20.0])
        assert smape(y, y) < 1e-6

    def test_range(self):
        rng = np.random.default_rng(0)
        y_true = rng.uniform(1, 100, 100)
        y_pred = rng.uniform(1, 100, 100)
        s = smape(y_true, y_pred)
        assert 0 <= s <= 200


class TestR2:
    def test_perfect_fit(self):
        y = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        assert abs(r2(y, y) - 1.0) < 1e-10

    def test_constant_prediction(self):
        y_true = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        y_pred = np.full(5, 3.0)  # predict mean
        assert abs(r2(y_true, y_pred)) < 1e-10

    def test_bad_prediction_negative(self):
        y_true = np.array([1.0, 2.0, 3.0])
        y_pred = np.array([10.0, 10.0, 10.0])
        assert r2(y_true, y_pred) < 0


class TestComputeAll:
    def test_returns_all_keys(self):
        y_true = np.array([10.0, 20.0, 30.0])
        y_pred = np.array([11.0, 19.0, 31.0])
        result = compute_all(y_true, y_pred)
        for key in ["mae", "rmse", "mape", "smape", "r2"]:
            assert key in result, f"Missing metric: {key}"

    def test_all_finite_for_valid_input(self):
        y_true = np.array([100.0, 200.0, 300.0])
        y_pred = np.array([110.0, 190.0, 310.0])
        result = compute_all(y_true, y_pred)
        for key, val in result.items():
            if key != "mape":
                assert np.isfinite(val), f"{key} is not finite: {val}"
