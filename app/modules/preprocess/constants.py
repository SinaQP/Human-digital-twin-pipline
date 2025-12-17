"""Constants for preprocess module."""
from datetime import datetime

DEFAULT_TARGET_SIGNAL = "HR"

DEFAULT_AGGREGATIONS = ["mean", "std", "min", "max", "last"]

JOB_STATUS_QUEUED = "queued"
JOB_STATUS_RUNNING = "running"
JOB_STATUS_DONE = "done"
JOB_STATUS_FAILED = "failed"

SUPPORTED_AGGREGATIONS = {
    "mean": "mean",
    "std": "std",
    "min": "min",
    "max": "max",
    "last": "last",
}

UNIX_EPOCH = datetime(1970, 1, 1)
