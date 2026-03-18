#!/usr/bin/env python

import argparse
import json
import logging
import sys
import time
from datetime import datetime

import numpy as np
import pandas as pd
import yaml


def setup_logging(log_file):
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.DEBUG)
    
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger


def load_config(config_path):
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        raise ValueError(f"Config file not found: {config_path}")
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML format: {e}")
    
    required_fields = ['seed', 'window', 'version']
    for field in required_fields:
        if field not in config:
            raise ValueError(f"Missing required config field: {field}")
    
    if isinstance(config['seed'], str):
        config['seed'] = int(config['seed'])
    if isinstance(config['window'], str):
        config['window'] = int(config['window'])
    
    if not isinstance(config['seed'], int) or config['seed'] < 0:
        raise ValueError("Config 'seed' must be a non-negative integer")
    
    if not isinstance(config['window'], int) or config['window'] < 1:
        raise ValueError("Config 'window' must be a positive integer")
    
    if not isinstance(config['version'], str):
        raise ValueError("Config 'version' must be a string")
    
    return config


def load_dataset(input_path):
    try:
        df = pd.read_csv(input_path)
    except FileNotFoundError:
        raise ValueError(f"Input file not found: {input_path}")
    except pd.errors.EmptyDataError:
        raise ValueError(f"Input file is empty: {input_path}")
    except pd.errors.ParserError as e:
        raise ValueError(f"Invalid CSV format: {e}")
    
    if len(df) == 0:
        raise ValueError("Dataset is empty")
    
    if 'close' not in df.columns:
        raise ValueError(f"Missing required column 'close'. Available columns: {list(df.columns)}")
    
    try:
        df['close'] = pd.to_numeric(df['close'])
    except Exception as e:
        raise ValueError(f"Column 'close' contains non-numeric values: {e}")
    
    return df


def compute_rolling_mean(data, window):
    rolling_mean = data['close'].rolling(window=window, min_periods=window).mean()
    return rolling_mean


def generate_signals(close, rolling_mean):
    signals = np.where(rolling_mean.notna(), 
                       (close > rolling_mean).astype(int), 
                       np.nan)
    return signals


def calculate_metrics(df, signals, window, seed, version, latency_ms, rows_processed):
    valid_signals = signals[~np.isnan(signals)]
    signal_rate = np.mean(valid_signals) if len(valid_signals) > 0 else 0.0
    
    metrics = {
        "version": version,
        "rows_processed": rows_processed,
        "metric": "signal_rate",
        "value": round(signal_rate, 4),
        "latency_ms": latency_ms,
        "seed": seed,
        "status": "success"
    }
    
    return metrics


def write_metrics(metrics, output_path):
    try:
        with open(output_path, 'w') as f:
            json.dump(metrics, f, indent=2)
    except Exception as e:
        raise ValueError(f"Failed to write metrics file: {e}")


def main():
    parser = argparse.ArgumentParser(description='MLOps batch job: Rolling mean signal generation')
    parser.add_argument('--input', required=True, help='Input CSV file path')
    parser.add_argument('--config', required=True, help='Config YAML file path')
    parser.add_argument('--output', required=True, help='Output metrics JSON file path')
    parser.add_argument('--log-file', required=True, help='Log file path')
    
    args = parser.parse_args()
    
    logger = setup_logging(args.log_file)
    
    start_time = time.time()
    logger.info("=" * 60)
    logger.info(f"Job started at {datetime.now().isoformat()}")
    logger.info("=" * 60)
    
    try:
        logger.info("Loading configuration...")
        config = load_config(args.config)
        logger.info(f"[OK] Config loaded: seed={config['seed']}, window={config['window']}, version={config['version']}")
        
        np.random.seed(config['seed'])
        logger.info(f"[OK] Random seed set to {config['seed']}")
        
        logger.info("Loading dataset...")
        df = load_dataset(args.input)
        rows_processed = len(df)
        logger.info(f"[OK] Dataset loaded: {rows_processed} rows")
        logger.info(f"[OK] Columns: {list(df.columns)}")
        
        logger.info(f"Computing rolling mean with window={config['window']}...")
        rolling_mean = compute_rolling_mean(df, config['window'])
        logger.info(f"[OK] Rolling mean computed")
        logger.info(f"  - First {config['window']-1} rows have NaN values")
        logger.info(f"  - Valid rolling mean values: {rolling_mean.notna().sum()}")
        
        logger.info("Generating binary signals...")
        signals = generate_signals(df['close'].values, rolling_mean)
        logger.info(f"[OK] Signals generated")
        logger.info(f"  - Total signals: {len(signals)}")
        logger.info(f"  - Valid signals (non-NaN): {(~np.isnan(signals)).sum()}")
        logger.info(f"  - Signal=1 count: {int(np.nansum(signals))}")
        logger.info(f"  - Signal=0 count: {int((~np.isnan(signals)).sum() - np.nansum(signals))}")
        
        end_time = time.time()
        latency_ms = int((end_time - start_time) * 1000)
        
        logger.info("Calculating metrics...")
        metrics = calculate_metrics(
            df, 
            signals, 
            config['window'], 
            config['seed'], 
            config['version'],
            latency_ms,
            rows_processed
        )
        logger.info(f"[OK] Metrics calculated:")
        logger.info(f"  - Signal rate: {metrics['value']}")
        logger.info(f"  - Latency: {metrics['latency_ms']}ms")
        
        logger.info("Writing metrics to JSON...")
        write_metrics(metrics, args.output)
        logger.info(f"[OK] Metrics written to {args.output}")
        
        logger.info("=" * 60)
        logger.info("[OK] JOB COMPLETED SUCCESSFULLY")
        logger.info("=" * 60)
        logger.info(f"Job ended at {datetime.now().isoformat()}")
        logger.info(f"Total duration: {latency_ms}ms")
        
        print("\n" + "=" * 60)
        print("FINAL METRICS")
        print("=" * 60)
        print(json.dumps(metrics, indent=2))
        
        return 0
        
    except Exception as e:
        error_msg = str(e)
        logger.error("=" * 60)
        logger.error(f"[FAIL] JOB FAILED: {error_msg}")
        logger.error("=" * 60)
        
        end_time = time.time()
        latency_ms = int((end_time - start_time) * 1000)
        
        error_metrics = {
            "version": "unknown",
            "status": "error",
            "error_message": error_msg,
            "latency_ms": latency_ms
        }
        
        try:
            config = load_config(args.config)
            error_metrics["version"] = config.get("version", "unknown")
        except:
            pass
        
        try:
            write_metrics(error_metrics, args.output)
            logger.info(f"Error metrics written to {args.output}")
        except Exception as write_error:
            logger.error(f"Failed to write error metrics: {write_error}")
        
        print("\n" + "=" * 60)
        print("ERROR - METRICS WRITTEN")
        print("=" * 60)
        print(json.dumps(error_metrics, indent=2))
        
        return 1


if __name__ == '__main__':
    sys.exit(main())
