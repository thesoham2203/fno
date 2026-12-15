"""marketlens_vol — Deployable Indian Index Volatility Forecasting, Bands & VRP Toolkit."""

from .calibrator import (
    DEFAULT_CALIBRATION_PATH,
    DEFAULT_DAILY_FEATURES_PATH,
    DEFAULT_MODELS_PATH,
    FIXED_NOTE,
    LONG_HORIZON_ALL_REGIME_MIN_H,
    SPARSE_PRIOR_N,
    VRP_HISTORY_DAYS,
    VRP_LEGACY_HISTORY_DAYS,
    build_calibration_dict,
    build_causal_m4a_features,
    fit_and_save_production_models,
    save_calibration_json,
    shrink_multiplier,
)
from .forecaster import (
    clear_caches,
    expected_move_bands,
    forecast_vol,
    get_vrp_history,
    load_calibration,
    load_model_store,
    vrp_snapshot,
)
from .prediction_log import (
    DEFAULT_LOG_PATH,
    append_prediction,
    initialize_log_from_close,
    migrate_prediction_log_banknifty_vrp,
    migrate_prediction_log_vrp_756_and_long_all,
    score_log,
)


def __getattr__(name: str):
    if name == "generate_symbol_report":
        from .report import generate_symbol_report

        return generate_symbol_report
    if name in ("detect_incoming_files", "ingest_incoming", "run_validation_gate"):
        from . import incoming as _inc

        return getattr(_inc, name)
    raise AttributeError(f"module 'marketlens_vol' has no attribute {name!r}")

__all__ = [
    "DEFAULT_CALIBRATION_PATH",
    "DEFAULT_DAILY_FEATURES_PATH",
    "DEFAULT_MODELS_PATH",
    "DEFAULT_LOG_PATH",
    "FIXED_NOTE",
    "SPARSE_PRIOR_N",
    "VRP_HISTORY_DAYS",
    "VRP_LEGACY_HISTORY_DAYS",
    "LONG_HORIZON_ALL_REGIME_MIN_H",
    "shrink_multiplier",
    "expected_move_bands",
    "forecast_vol",
    "vrp_snapshot",
    "get_vrp_history",
    "load_calibration",
    "load_model_store",
    "clear_caches",
    "build_calibration_dict",
    "build_causal_m4a_features",
    "save_calibration_json",
    "fit_and_save_production_models",
    "append_prediction",
    "score_log",
    "initialize_log_from_close",
    "migrate_prediction_log_banknifty_vrp",
    "migrate_prediction_log_vrp_756_and_long_all",
    "generate_symbol_report",
    "detect_incoming_files",
    "ingest_incoming",
    "run_validation_gate",
]
