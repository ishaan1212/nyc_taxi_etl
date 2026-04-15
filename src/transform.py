from pathlib import Path
import duckdb
import yaml
from src.utils import setup_logger


logger = setup_logger()


def load_config(config_path: str = "config/config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def write_transformed_dataset(staging_file_path: str, transformed_output_path: str) -> None:
    con = duckdb.connect()

    query = f"""
    COPY (
        SELECT
            VendorID AS vendor_id,
            tpep_pickup_datetime AS pickup_datetime,
            tpep_dropoff_datetime AS dropoff_datetime,
            passenger_count,
            trip_distance,
            RatecodeID AS rate_code_id,
            PULocationID AS pickup_location_id,
            DOLocationID AS dropoff_location_id,
            payment_type,
            fare_amount,
            extra,
            mta_tax,
            tip_amount,
            tolls_amount,
            improvement_surcharge,
            total_amount,
            trip_date,
            pickup_year,
            pickup_month,
            trip_duration_minutes,
            ROUND(trip_duration_minutes / 60.0, 2) AS trip_duration_hours,
            CASE
                WHEN trip_distance > 0 THEN ROUND(fare_amount / trip_distance, 2)
                ELSE NULL
            END AS fare_per_mile,
            CASE
                WHEN trip_duration_minutes > 0 THEN ROUND(fare_amount / trip_duration_minutes, 2)
                ELSE NULL
            END AS fare_per_minute
        FROM read_parquet('{staging_file_path}')
        WHERE passenger_count >= 0
          AND trip_duration_minutes > 0
          AND trip_duration_minutes <= 1440
          AND trip_distance >= 0
    ) TO '{transformed_output_path}' (FORMAT PARQUET);
    """

    con.execute(query)
    logger.info(f"Transformed dataset written to: {transformed_output_path}")


def run_transformation() -> None:
    logger.info("Starting transformation step")

    config = load_config()

    staging_file = Path(config["paths"]["staging_data"]) / config["outputs"]["staging_file"]
    curated_dir = Path(config["paths"]["curated_data"])
    curated_dir.mkdir(parents=True, exist_ok=True)

    transformed_output = curated_dir / "yellow_taxi_transformed.parquet"
    write_transformed_dataset(str(staging_file), str(transformed_output))

    logger.info("Transformation step completed successfully")


if __name__ == "__main__":
    run_transformation()