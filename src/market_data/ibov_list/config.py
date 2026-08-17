from pathlib import Path
from market_data.config import get_project_root


DEFAULT_FILE_NAME = "IBOV_LIST.csv"


def get_output_dir() -> Path:
    output_dir = get_project_root() / "output"
    output_dir.mkdir(exist_ok=True)
    return output_dir


def get_file_path(file_name: str = DEFAULT_FILE_NAME) -> Path:
    return get_output_dir() / file_name

# código atualizado e revisado em pares por humano em 16 de agosto de 2026
# código revisado e corrigido por IA em 17 de agosto de 2026