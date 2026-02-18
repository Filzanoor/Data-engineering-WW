"""
Vehicle Cooling System Health & Degradation Pipeline
-----------------------------------------------------
Full end-to-end telematics processing:

1. Validation
2. Hard Filters
3. Missing Handling
4. Baseline Computation
5. Rolling Feature Engineering
6. Subscores
7. Instant Risk
8. Degradation Model
9. Remaining Useful Life (RUL)

Author: Your Name
"""

import pandas as pd
import numpy as np

# ==========================================================
# CONFIGURATION
# ==========================================================

REQUIRED_COLUMNS = [
    "enginePowerState.value",
    "ts",
    "speed.value",
    "engineHours.value",
    "odometer.value",
    "engineCoolantTemperature.value",
    "engineCoolantLevel.value",
    "engineOilTemperature.value",
    "engineOilPressure.value",
]
# config.py
"""
Configuration file for telematics-based engine degradation pipeline.
Includes required signals, thresholds, and constants.
"""

# Required columns in the dataset
REQUIRED_COLUMNS = [
    "ts",
    "engineCoolantTemperature.value",
    "engineCoolantLevel.value",
    "enginePowerState.value",
    "engineHours.value",
    "odometer.value",
    "speed.value",
    "engineOilTemperature.value",
    "engineOilPressure.value",
]

# Engine ON state value in dataset
ENGINE_ON_STATE = "ENGINE_ON"

# Vehicle grouping column (optional)
VEHICLE_ID_COL = None  # Example: "vehicleId"

# Timestamp column
TIMESTAMP_COL = "ts"

# Hard Filtering thresholds
MIN_SPEED = 5  # Minimum speed to keep row
ENGINE_HOURS_LARGE_NEG_THRESHOLD = 10  # Large negative jump in engine hours

# config.py (additions for Missing Value Handling)
"""
Thresholds and parameters for Missing Value Handling Module
"""

# Window size for median imputation
MEDIAN_FILL_WINDOW = 3

# config.py (additions for Operating Context)
"""
Operating context thresholds (mph or km/h depending on dataset)
"""

IDLE_SPEED_MAX = 5       # Speed < 5 → Idle
DRIVING_SPEED_MAX = 55   # 5 ≤ speed < 55 → Driving
# speed ≥ 55 → Highway


# config.py (additions for Weekly Baseline)
"""
Baseline computation parameters
"""

# Number of days to consider for weekly baseline
BASELINE_WINDOW_DAYS = 7

# Signals to compute baseline for
BASELINE_SIGNALS = [
    "engineCoolantTemperature.value",
    "engineCoolantLevel.value",
    "engineOilTemperature.value",
    "engineOilPressure.value",
    # Delta (oil - coolant) will be computed in calculations
]



# config.py
"""
Global thresholds and constants for feature engineering
"""

# config.py
"""
Central configuration for thresholds and constants
"""

# IQR-based margin scaling
IQR_MULTIPLIER = 1.5

# Clamp bounds for margin (in Fahrenheit)
OVERTEMP_MARGIN_MIN_F = 5.0
OVERTEMP_MARGIN_MAX_F = 25.0

# Minimum speed to consider valid operation
MIN_VALID_SPEED = 5.0

# Rolling windows (hours)
WINDOW_24H = 24
WINDOW_168H = 168


# config.py

# Thresholds for Mean Coolant Temperature Deviation (in °F)
COOLANT_TEMP_LOW_THRESHOLD = 5     # Below or equal -> subscore = 0
COOLANT_TEMP_HIGH_THRESHOLD = 25   # Above or equal -> subscore = 1


P95_LOW = 10   # Subscore = 0 if deviation <= 10°F
P95_HIGH = 35  # Subscore = 1 if deviation >= 35°F



COMBINED_TEMP_MEAN_WEIGHT = 0.4
COMBINED_TEMP_P95_WEIGHT = 0.6


OVER_TEMP_LOW = 0.05   # 5%
OVER_TEMP_HIGH = 0.40  # 40%


# Thresholds for Thermal Variance
THERMAL_VAR_LOW = 4    # L = 4°F
THERMAL_VAR_HIGH = 16  # H = 16°F



COOLANT_LOSS_LOW = 0.2   # % per 100h
COOLANT_LOSS_HIGH = 2.0  # % per 100h


OILCOOL_GAP_LOW = 3   # °F
OILCOOL_GAP_HIGH = 12 # °F

ENGINE_ON_STATE = "ENGINE_ON"
MIN_SPEED = 5
MIN_VALID_SPEED = 5
WINDOW_24H = 24
WINDOW_168H = 168

ALPHA = 1 / 2000
GAMMA = 2
DELTA_T = 1

# ==========================================================
# 1️⃣ DATA VALIDATION
# ==========================================================

def load_hourly_telematics(df: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame")

    df = df.copy()
    df.columns = df.columns.str.strip()

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")

    df["ts"] = pd.to_datetime(df["ts"], format="mixed", dayfirst=True, utc=True)
    df["ts"] = df["ts"].dt.tz_convert(None)

    return df.sort_values("ts").reset_index(drop=True)

# ==========================================================
# 2️⃣ HARD FILTERS
# ==========================================================

def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Engine ON
    df = df[df["enginePowerState.value"] == ENGINE_ON_STATE]

    # Speed filter
    df = df[df["speed.value"] >= MIN_SPEED]

    return df.reset_index(drop=True)

# ==========================================================
# 3️⃣ MISSING HANDLING
# ==========================================================

def fill_missing_with_median(series: pd.Series, window=24):
    filled = series.copy()
    for i in range(len(series)):
        if pd.isna(series.iloc[i]):
            prev = series.iloc[max(0, i-window):i].dropna()
            if len(prev) > 0:
                filled.iloc[i] = prev.median()
    return filled

def handle_missing(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in REQUIRED_COLUMNS:
        if col in df.columns:
            df[col] = fill_missing_with_median(df[col])
    return df

# ==========================================================
# 4️⃣ BASELINE
# ==========================================================

def compute_baseline(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["engineCoolantTemperature.value_baseline"] = (
        df["engineCoolantTemperature.value"]
        .rolling(WINDOW_168H, min_periods=1)
        .median()
    )

    df["engineOilPressure.value_baseline"] = (
        df["engineOilPressure.value"]
        .rolling(WINDOW_168H, min_periods=1)
        .median()
    )

    df["oil_coolant_delta"] = (
        df["engineOilTemperature.value"]
        - df["engineCoolantTemperature.value"]
    )

    df["oil_coolant_delta_baseline"] = (
        df["oil_coolant_delta"]
        .rolling(WINDOW_168H, min_periods=1)
        .median()
    )

    return df

# ==========================================================
# 5️⃣ ROLLING FEATURES
# ==========================================================

def compute_rolling_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Coolant
    df["ct_mean_24h"] = df["engineCoolantTemperature.value"].rolling(24, min_periods=1).mean()
    df["ct_p95_24h"] = df["engineCoolantTemperature.value"].rolling(24, min_periods=1).quantile(0.95)
    df["ct_var_24h"] = df["engineCoolantTemperature.value"].rolling(24, min_periods=2).var().fillna(0)

    # Oil pressure stress
    def op_stress(window):
        baseline = window.median()
        deviation = np.abs(window - baseline) / max(baseline, 1e-6)
        instability = window.std() / max(window.mean(), 1e-6)
        return min(max(deviation.mean() + instability, 0), 1)

    df["feat_op_stress_24h"] = (
        df["engineOilPressure.value"]
        .rolling(24, min_periods=2)
        .apply(op_stress, raw=False)
        .fillna(0)
    )

    return df

# ==========================================================
# 6️⃣ SUBSCORES
# ==========================================================

def compute_subscores(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Mean temp deviation
    df["Mean_coolant_temp_deviation"] = (
        df["ct_mean_24h"] -
        df["engineCoolantTemperature.value_baseline"]
    )

    df["Mean_coolant_temp_subscore"] = (
        (df["Mean_coolant_temp_deviation"] - 5) / (25 - 5)
    ).clip(0,1)

    # Thermal variance
    df["thermal_variance_subscore"] = (
        (df["ct_var_24h"] - 4) / (16 - 4)
    ).clip(0,1)

    return df

# ==========================================================
# 7️⃣ INSTANT RISK
# ==========================================================

def compute_instant_risk(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["instant_risk"] = (
        0.4 * df["Mean_coolant_temp_subscore"] +
        0.15 * df["thermal_variance_subscore"] +
        0.05 * df["feat_op_stress_24h"]
    ).clip(0,1)

    return df

# ==========================================================
# 8️⃣ DEGRADATION
# ==========================================================

def compute_degradation(df: pd.DataFrame) -> pd.DataFrame:
    dp = []
    prev = 0.0

    for ir in df["instant_risk"]:
        new = prev + ALPHA * (ir ** GAMMA)
        new = min(1.0, new)
        dp.append(new)
        prev = new

    df["degradation_prob"] = dp
    return df

# ==========================================================
# 9️⃣ RUL
# ==========================================================

def compute_rul(df: pd.DataFrame) -> pd.DataFrame:
    df["rul_percent"] = (1 - df["degradation_prob"]) * 100
    return df

# ==========================================================
# 🔟 MASTER PIPELINE
# ==========================================================

def run_full_pipeline(df: pd.DataFrame) -> pd.DataFrame:

    df = load_hourly_telematics(df)
    df = apply_filters(df)
    df = handle_missing(df)
    df = compute_baseline(df)
    df = compute_rolling_features(df)
    df = compute_subscores(df)
    df = compute_instant_risk(df)
    df = compute_degradation(df)
    df = compute_rul(df)

    return df

# ==========================================================
# EXECUTION EXAMPLE
# ==========================================================

if __name__ == "__main__":
    df = pd.read_csv("exported_data.csv")
    result = run_full_pipeline(df)
    print(result.tail())
