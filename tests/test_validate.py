from pathlib import Path
from src.validate import file_must_exist


def test_file_must_exist_passes_for_existing_file():
    current_file = Path(__file__)
    file_must_exist(current_file)