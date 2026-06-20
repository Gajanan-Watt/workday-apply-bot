import os

ROOT_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_DIR  = os.path.join(ROOT_DIR, "config")
DATA_DIR    = os.path.join(ROOT_DIR, "data")
LOG_DIR     = os.path.join(ROOT_DIR, "logs")
PROFILE_DIR = os.path.join(ROOT_DIR, "browser_profile")
DB_PATH     = os.path.join(DATA_DIR, "applied_jobs.db")
