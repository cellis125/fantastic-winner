
import os
import time
import numpy as np
import pandas as pd
from flask import Flask, request
from trading import evaluate_strategy_live_from_dataset

app = Flask(__name__)

symbol = "EURUSD"
PERSIST_DATASET = os.getenv("PERSIST_DATASET", "1") == "1"
HOST = os.getenv("MAIN_AUTOMATE_HOST", "127.0.0.1")
PORT = int(os.getenv("MAIN_AUTOMATE_PORT", "5000"))

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def _find_project_root():
    candidates = [os.path.dirname(SCRIPT_DIR), SCRIPT_DIR, os.getcwd(), os.path.dirname(os.getcwd())]
    for base in candidates:
        if os.path.isdir(os.path.join(base, "Scripts")) and os.path.isdir(os.path.join(base, "Datasets")):
            return base
    return os.path.dirname(SCRIPT_DIR)

PROJECT_ROOT = _find_project_root()
SCRIPTS_DIR = os.path.join(PROJECT_ROOT, "Scripts")
DATASETS_DIR = os.path.join(PROJECT_ROOT, "Datasets")
_FILE_CACHE = {}

def get_file_modification_time(file_path):
    try:
        return os.path.getmtime(file_path)
    except FileNotFoundError:
        return None

def _load_int_file_cached(file_path, default=0):
    mtime = get_file_modification_time(file_path)
    cached = _FILE_CACHE.get(file_path)
    if cached is not None and cached[0] == mtime:
        return cached[1]
    try:
        with open(file_path, "r") as file:
            value = int(file.read().strip())
    except (FileNotFoundError, ValueError):
        value = default
    _FILE_CACHE[file_path] = (mtime, value)
    return value

def _load_float_file_cached(file_path, default=1.0):
    mtime = get_file_modification_time(file_path)
    cached = _FILE_CACHE.get(file_path)
    if cached is not None and cached[0] == mtime:
        return cached[1]
    try:
        with open(file_path, "r") as file:
            value = float(file.read().strip())
    except (FileNotFoundError, ValueError):
        value = default
    _FILE_CACHE[file_path] = (mtime, value)
    return value

def parse_request_dataset(raw_bytes):
    text = raw_bytes.decode("utf-8", errors="ignore").strip("' \x00\n\r\t")
    arr = np.fromstring(text, sep=",", dtype=np.float64)
    if arr.size == 0:
        raise ValueError("No numeric data received.")
    if arr.size % 4 != 0:
        raise ValueError(f"Data size {arr.size} is not compatible with 4 columns.")
    return pd.DataFrame(arr.reshape((-1, 4)), columns=["ATR", "Close", "High", "Low"])

def persist_dataset(dataset, symbol_name):
    os.makedirs(DATASETS_DIR, exist_ok=True)
    dataset.to_csv(os.path.join(DATASETS_DIR, f"{symbol_name}_raw_data.csv"), index=False)

def execute_strategy(strategy_number, dataset):
    ratef_path = os.path.join(SCRIPTS_DIR, "EURUSD_rateF.txt")
    sensitivity_path = os.path.join(SCRIPTS_DIR, "EURUSD_sensitivity.txt")
    rateF = _load_int_file_cached(ratef_path, default=100)
    sensitivity = _load_float_file_cached(sensitivity_path, default=1.0)
    return evaluate_strategy_live_from_dataset(strategy_number=strategy_number, rateF=rateF, sensitivity=sensitivity, dataset=dataset, live_tail=None)

@app.route("/", methods=["PUT"])
def index():
    dataset = parse_request_dataset(request.data)
    if PERSIST_DATASET:
        persist_dataset(dataset, symbol)
    strategy_path = os.path.join(SCRIPTS_DIR, f"{symbol}_strategy_picker.txt")
    strategy_number = _load_int_file_cached(strategy_path, default=0)
    file_modification_time = get_file_modification_time(strategy_path)
    last_execution_time = time.time() - 5 * 60
    file_updated = bool(file_modification_time and file_modification_time > last_execution_time)
    control = execute_strategy(strategy_number, dataset)
    if not file_updated:
        control[2] = 0
    return ",".join(map(str, control))

if __name__ == "__main__":
    app.run(host=HOST, port=PORT, threaded=True)
