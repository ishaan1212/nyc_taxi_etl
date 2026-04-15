from pathlib import Path
import duckdb
import yaml
from src.utils import setup_logger


logger = setup_logger()


def load_config(config_path: str = "config/config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def write_daily_summary(transformed_file_path: str, output_file_path: str) -> None:
    con = duckdb.connect()

    query = f"""
    COPY (
        SELECT
            trip_date,
            COUNT(*) AS total_trips,
            ROUND(AVG(trip_distance), 2) AS avg_trip_distance,
            ROUND(AVG(trip_duration_minutes), 2) AS avg_trip_duration_minutes,
            ROUND(AVG(fare_amount), 2) AS avg_fare_amount,
            ROUND(AVG(total_amount), 2) AS avg_total_amount,
            ROUND(SUM(total_amount), 2) AS total_revenue
        FROM read_parquet('{transformed_file_path}')
        GROUP BY trip_date
        ORDER BY trip_date
    ) TO '{output_file_path}' (FORMAT PARQUET);
    """

    con.execute(query)
    logger.info(f"Daily summary written to: {output_file_path}")


def write_payment_type_summary(transformed_file_path: str, output_file_path: str) -> None:
    con = duckdb.connect()

    query = f"""
    COPY (
        SELECT
            payment_type,
            COUNT(*) AS total_trips,
            ROUND(AVG(fare_amount), 2) AS avg_fare_amount,
            ROUND(AVG(total_amount), 2) AS avg_total_amount,
            ROUND(SUM(total_amount), 2) AS total_revenue
        FROM read_parquet('{transformed_file_path}')
        GROUP BY payment_type
        ORDER BY total_revenue DESC
    ) TO '{output_file_path}' (FORMAT PARQUET);
    """

    con.execute(query)
    logger.info(f"Payment summary written to: {output_file_path}")


def write_monthly_summary(transformed_file_path: str, output_file_path: str) -> None:
    con = duckdb.connect()

    query = f"""
    COPY (
        SELECT
            pickup_year,
            pickup_month,
            COUNT(*) AS total_trips,
            ROUND(AVG(trip_distance), 2) AS avg_trip_distance,
            ROUND(AVG(total_amount), 2) AS avg_total_amount,
            ROUND(SUM(total_amount), 2) AS total_revenue
        FROM read_parquet('{transformed_file_path}')
        GROUP BY pickup_year, pickup_month
        ORDER BY pickup_year, pickup_month
    ) TO '{output_file_path}' (FORMAT PARQUET);
    """

    con.execute(query)
    logger.info(f"Monthly summary written to: {output_file_path}")


def run_load() -> None:
    logger.info("Starting load step")

    config = load_config()

    curated_dir = Path(config["paths"]["curated_data"])
    curated_dir.mkdir(parents=True, exist_ok=True)

    transformed_file = curated_dir / "yellow_taxi_transformed.parquet"

    daily_summary_file = curated_dir / config["outputs"]["daily_summary_file"]
    payment_summary_file = curated_dir / config["outputs"]["payment_summary_file"]
    monthly_summary_file = curated_dir / config["outputs"]["monthly_summary_file"]

    write_daily_summary(str(transformed_file), str(daily_summary_file))
    write_payment_type_summary(str(transformed_file), str(payment_summary_file))
    write_monthly_summary(str(transformed_file), str(monthly_summary_file))

    logger.info("Load step completed successfully")


if __name__ == "__main__":
    run_load()