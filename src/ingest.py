from pathlib import Path
import duckdb
import yaml
from src.utils import setup_logger


logger = setup_logger()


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
            logger.warning(f"File not found: {file_path}")

    return files


def build_file_list_sql(file_paths: list[str]) -> str:
    return ", ".join([f"'{file_path}'" for file_path in file_paths])


def create_staging_dataset(file_paths: list[str], output_path: str) -> None:
    if not file_paths:
        raise ValueError("No parquet files found for ingestion.")

    con = duckdb.connect()
    files_sql = build_file_list_sql(file_paths)

    query = f"""
    COPY (
        SELECT
            VendorID,
            tpep_pickup_datetime,
            tpep_dropoff_datetime,
            passenger_count,
            trip_distance,
            RatecodeID,
            PULocationID,
            DOLocationID,
            payment_type,
            fare_amount,
            extra,
            mta_tax,
            tip_amount,
            tolls_amount,
            improvement_surcharge,
            total_amount,
            CAST(tpep_pickup_datetime AS DATE) AS trip_date,
            YEAR(tpep_pickup_datetime) AS pickup_year,
            MONTH(tpep_pickup_datetime) AS pickup_month,
            DATE_DIFF(
                'minute',
                tpep_pickup_datetime,
                tpep_dropoff_datetime
            ) AS trip_duration_minutes
        FROM read_parquet([{files_sql}])
        WHERE tpep_pickup_datetime IS NOT NULL
          AND tpep_dropoff_datetime IS NOT NULL
          AND tpep_dropoff_datetime >= tpep_pickup_datetime
          AND trip_distance >= 0
          AND fare_amount >= 0
          AND total_amount >= 0
    ) TO '{output_path}' (FORMAT PARQUET);
    """

    con.execute(query)
    logger.info(f"Staging dataset written to: {output_path}")


def run_ingestion() -> None:
    logger.info("Starting ingestion step")

    config = load_config()

    raw_dir = config["paths"]["raw_data"]
    staging_dir = Path(config["paths"]["staging_data"])
    taxi_type = config["dataset"]["taxi_type"]
    year = config["dataset"]["year"]
    months = config["dataset"]["months"]
    staging_file = config["outputs"]["staging_file"]

    staging_dir.mkdir(parents=True, exist_ok=True)
    output_path = staging_dir / staging_file

    parquet_files = get_raw_files(raw_dir, taxi_type, year, months)
    create_staging_dataset(parquet_files, str(output_path))

    logger.info("Ingestion step completed successfully")


if __name__ == "__main__":
    run_ingestion()