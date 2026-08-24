from pathlib import Path
from market_data.config import get_project_root


def get_ibov_list_path() -> Path:
    return get_project_root() / "output" / "IBOV_LIST.csv"


def get_quotes_output_path() -> Path:
    return get_project_root() / "output" / "ibov_quotes_long.csv"
