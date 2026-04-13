from pathlib import Path
import duckdb
import yaml


def load_config():
    with open("config/config.yaml", "r") as f:
        return yaml.safe_load(f)


def get_files(raw_dir, taxi_type, year, months):
    files = []
    for m in months:
        file = Path(raw_dir) / f"{taxi_type}_tripdata_{year}-{m}.parquet"
        if file.exists():
            files.append(str(file))
        else:
            print(f"Missing: {file}")
    return files


def inspect(files):
    con = duckdb.connect()

    for f in files:
        print(f"\n--- {f} ---")

        df = con.execute(f"SELECT * FROM read_parquet('{f}') LIMIT 5").df()
        print(df)

        schema = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{f}')").df()
        print("\nSchema:")
        print(schema)


if __name__ == "__main__":
    config = load_config()

    files = get_files(
        config["paths"]["raw_data"],
        config["dataset"]["taxi_type"],
        config["dataset"]["year"],
        config["dataset"]["months"]
    )

    inspect(files)