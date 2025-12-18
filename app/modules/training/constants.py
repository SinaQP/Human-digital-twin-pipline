"""Constants for training module."""

JOB_STATUS_QUEUED = "queued"
JOB_STATUS_RUNNING = "running"
JOB_STATUS_PREPARED = "prepared"
JOB_STATUS_DONE = "done"
JOB_STATUS_FAILED = "failed"

DEFAULT_MODEL_TYPE = "ridge"
DEFAULT_TARGET_KEY = "HR_next"
DEFAULT_TRAIN_RATIO = 0.8

SUPPORTED_MODEL_TYPES = ["ridge", "linear"]
