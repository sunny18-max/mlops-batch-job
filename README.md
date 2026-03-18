# MLOps Batch Job: Rolling Mean Signal Generation

A minimal MLOps-style batch job that demonstrates **reproducibility**, **observability**, and **deployment readiness**. This project computes rolling mean signals from OHLCV (stock market) data and is suitable for trading signal pipelines.

## Overview

This batch job:
- Loads configuration from YAML
- Reads OHLCV data from CSV (10,000 rows)
- Computes rolling mean on the close price
- Generates binary signals (1 if close > rolling_mean, else 0)
- Writes structured metrics JSON + detailed logs
- Runs locally and inside Docker

## Project Structure

```
.
├── run.py              # Main batch job implementation
├── config.yaml         # Configuration file (seed, window, version)
├── data.csv            # Sample OHLCV dataset (10,000 rows)
├── requirements.txt    # Python dependencies
├── Dockerfile          # Docker container configuration
├── README.md           # This file
├── metrics.json        # Sample output (success case)
└── run.log             # Sample log output
```

## Prerequisites

- **Local run**: Python 3.9+, pip
- **Docker run**: Docker installed and running

## Local Installation

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the job

```bash
python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log
```

### Command-line arguments

| Argument    | Required | Description                    |
|-------------|----------|--------------------------------|
| `--input`   | Yes      | Input CSV file path            |
| `--config`  | Yes      | Config YAML file path          |
| `--output`  | Yes      | Output metrics JSON file path  |
| `--log-file`| Yes      | Log file path                  |

### Example local run

```bash
python run.py \
  --input data.csv \
  --config config.yaml \
  --output metrics.json \
  --log-file run.log
```

## Docker Usage

### 1. Build the Docker image

```bash
docker build -t mlops-task .
```

### 2. Run the container

```bash
docker run --rm mlops-task
```

This will:
- Mount the container
- Run the batch job with embedded config and data
- Generate `metrics.json` and `run.log` in `/app/output`
- Print the final metrics JSON to stdout
- Exit with code 0 on success, non-zero on failure

### Extract output files from Docker

To copy generated files to your local machine:

```bash
# Create output directory
docker run --rm -v $(pwd)/output:/app/output mlops-task

# On Windows, use:
docker run --rm -v %cd%\output:/app/output mlops-task
```

## Configuration (config.yaml)

```yaml
seed: 42              # Random seed for reproducibility
window: 5             # Rolling window size (in rows)
version: "v1"         # Version identifier
```

## Input Data (data.csv)

CSV format with OHLCV columns:
- `timestamp`: Datetime of the price candle
- `open`: Opening price
- `high`: Highest price in period
- `low`: Lowest price in period
- `close`: Closing price (required for computation)
- `volume`: Trading volume

**Format**: 10,000 rows, comma-separated values

### Example data

```
timestamp,open,high,low,close,volume
2020-01-01 00:00:00,100.15,100.45,99.95,100.25,1234567
2020-01-01 00:01:00,100.26,100.55,100.15,100.40,1345678
...
```

## Output

### Metrics JSON (metrics.json)

Success case:

```json
{
  "version": "v1",
  "rows_processed": 10000,
  "metric": "signal_rate",
  "value": 0.4990,
  "latency_ms": 127,
  "seed": 42,
  "status": "success"
}
```

Error case:

```json
{
  "version": "v1",
  "status": "error",
  "error_message": "Description of what went wrong",
  "latency_ms": 50
}
```

### Log Output (run.log)

Detailed logs including:
- Job start/end timestamps
- Configuration loaded and validated
- Number of rows processed
- Rolling mean computation details
- Signal generation statistics
- Metrics summary
- Any errors or validation failures

Example log snippet:

```
2024-03-18 14:32:45 - INFO - ============================================================
2024-03-18 14:32:45 - INFO - Job started at 2024-03-18T14:32:45.123456
2024-03-18 14:32:45 - INFO - ============================================================
2024-03-18 14:32:45 - INFO - Loading configuration...
2024-03-18 14:32:45 - INFO - ✓ Config loaded: seed=42, window=5, version=v1
2024-03-18 14:32:45 - INFO - ✓ Random seed set to 42
2024-03-18 14:32:45 - INFO - Loading dataset...
2024-03-18 14:32:45 - INFO - ✓ Dataset loaded: 10000 rows
2024-03-18 14:32:45 - INFO - ✓ Columns: ['timestamp', 'open', 'high', 'low', 'close', 'volume']
2024-03-18 14:32:45 - INFO - Computing rolling mean with window=5...
2024-03-18 14:32:45 - INFO - ✓ Rolling mean computed
```

## Key Features

### 1. Reproducibility
- Fixed random seed from config ensures deterministic runs
- All operations log their parameters
- Metrics include seed for tracing

### 2. Observability
- Comprehensive logging with timestamps
- Machine-readable JSON metrics
- Both success and error outputs
- Signal generation statistics

### 3. Robustness
- Input validation for config and data
- Graceful error handling with meaningful messages
- Metrics written in all cases (success and error)

### 4. Deployment Ready
- No hardcoded paths
- Single-command Docker execution
- Proper exit codes (0=success, 1=error)
- All outputs written to specified paths

## Algorithm Details

### Rolling Mean Computation
- Window size from config (default: 5)
- `NaN` handling: First `window-1` rows will be NaN (insufficient data)
- Uses pandas `rolling().mean()` with `min_periods=window`

### Signal Generation
- For each row where rolling mean is valid:
  - Signal = 1 if `close > rolling_mean`
  - Signal = 0 if `close <= rolling_mean`
- NaN signals are excluded from signal rate calculation

### Signal Rate
- Calculated as: `mean(valid_signals)` where `valid_signals` are non-NaN
- Range: 0.0 to 1.0 (proportion of 1-signals among valid rows)

## Error Handling

The job handles common errors gracefully:

| Error | Description |
|-------|-------------|
| Missing config file | YAML file not found |
| Invalid YAML | Malformed YAML syntax |
| Missing config field | Required fields (seed, window, version) not in config |
| Missing input file | CSV file not found |
| Invalid CSV | Malformed CSV or parser error |
| Empty file | CSV or config file is empty |
| Missing column | 'close' column not in CSV |
| Invalid data type | Non-numeric values in close column |

All errors result in:
- Error message in both log and console
- Error metrics JSON written
- Non-zero exit code

## Performance

Expected performance on local machine:
- **Processing**: ~100-200ms for 10,000 rows
- **Memory**: Minimal (~50MB)
- **Reproducibility**: 100% (identical results with same seed and config)

## Testing Checklist

- [x] Config loads correctly with all required fields
- [x] CSV data loads with 10,000 rows
- [x] Rolling mean computes correctly
- [x] Signals generate as expected (0 or 1)
- [x] Signal rate calculation is accurate
- [x] Metrics JSON has correct format
- [x] Logs contain expected information
- [x] Docker builds without errors
- [x] Docker runs and produces output
- [x] Exit code is 0 on success
- [x] No hardcoded paths

## Development

### Adding a new metric

Edit the `calculate_metrics()` function in `run.py` and add the new metric to the returned dictionary.

### Changing the window size

Modify the `window` value in `config.yaml`:

```yaml
seed: 42
window: 10  # Change this
version: "v1"
```

### Using different data

Replace `data.csv` with your CSV file (must have a `close` column):

```bash
python run.py --input your_data.csv --config config.yaml --output metrics.json --log-file run.log
```

## Troubleshooting

### Docker build fails
- Ensure you have Docker installed: `docker --version`
- Check internet connection (installing dependencies)
- Run from the project directory containing Dockerfile

### Docker run fails
- Check Docker is running: `docker ps`
- Ensure image built successfully: `docker images | grep mlops-task`
- Check permissions on output directory

### Metrics JSON not created
- Check file path is writable
- Check error message in log file
- Verify --output path is absolute or relative from run location

### Non-deterministic results
- Ensure config has explicit seed value
- Don't modify seed between runs
- Check no external randomness in data loading

## References

- [Pandas Rolling Window](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.rolling.html)
- [Python Logging](https://docs.python.org/3/library/logging.html)
- [Docker Documentation](https://docs.docker.com/)
- [YAML Specification](https://yaml.org/)

## License

Internal use for MetaStackerBandit MLOps pipeline.
