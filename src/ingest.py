from pathlib import Path
import duckdb
import yaml


def load_config(config_path: str = "config/config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def get_raw_files(raw_dir: str, taxi_type: str, year: int, months: list[str]) -> list[str]:
    files = []
    for month in months:
        filename = f"{taxi_type}_tripdata_{year}-{month}.parquet"
        file_path = Path(raw_dir) / filename

        if file_path.exists():
            files.append(str(file_path))
        else:
            print(f"[WARNING] File not found: {file_path}")

    return files


def inspect_parquet_files(file_paths: list[str]) -> None:
    if not file_paths:
        print("[ERROR] No parquet files found.")
        return

    con = duckdb.connect()

    for file_path in file_paths:
        print(f"\n{'=' * 80}")
        print(f"Inspecting file: {file_path}")
        print(f"{'=' * 80}")

        sample_query = f"""
        SELECT *
        FROM read_parquet('{file_path}')
        LIMIT 5
        """
        sample_df = con.execute(sample_query).df()
        print("\nSample rows:")
        print(sample_df)

        schema_query = f"""
        DESCRIBE SELECT * FROM read_parquet('{file_path}')
        """
        schema_df = con.execute(schema_query).df()
        print("\nSchema:")
        print(schema_df)

        count_query = f"""
        SELECT COUNT(*) AS row_count
        FROM read_parquet('{file_path}')
        """
        row_count_df = con.execute(count_query).df()
        print("\nRow count:")
        print(row_count_df)


if __name__ == "__main__":
    config = load_config()

    raw_dir = config["paths"]["raw_data"]
    taxi_type = config["dataset"]["taxi_type"]
    year = config["dataset"]["year"]
    months = config["dataset"]["months"]

    parquet_files = get_raw_files(raw_dir, taxi_type, year, months)
    inspect_parquet_files(parquet_files)