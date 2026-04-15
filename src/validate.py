from pathlib import Path
import duckdb
import yaml
from src.utils import setup_logger


logger = setup_logger()


def load_config(config_path: str = "config/config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def file_must_exist(file_path: Path) -> None:
    if not file_path.exists():
        raise FileNotFoundError(f"Required file not found: {file_path}")


def validate_row_count(con: duckdb.DuckDBPyConnection, file_path: str, dataset_name: str) -> None:
    query = f"SELECT COUNT(*) AS row_count FROM read_parquet('{file_path}')"
    row_count = con.execute(query).fetchone()[0]

    if row_count <= 0:
        raise ValueError(f"{dataset_name} has no rows.")

    logger.info(f"[PASS] {dataset_name}: row count = {row_count}")


def validate_required_columns(
    con: duckdb.DuckDBPyConnection,
    file_path: str,
    dataset_name: str,
    required_columns: list[str]
) -> None:
    query = f"DESCRIBE SELECT * FROM read_parquet('{file_path}')"
    schema_df = con.execute(query).df()
    actual_columns = set(schema_df["column_name"].tolist())

    missing_columns = [col for col in required_columns if col not in actual_columns]
    if missing_columns:
        raise ValueError(f"{dataset_name} is missing required columns: {missing_columns}")

    logger.info(f"[PASS] {dataset_name}: required columns are present")


def validate_no_nulls_in_columns(
    con: duckdb.DuckDBPyConnection,
    file_path: str,
    dataset_name: str,
    columns: list[str]
) -> None:
    for column in columns:
        query = f"""
        SELECT COUNT(*) AS null_count
        FROM read_parquet('{file_path}')
        WHERE {column} IS NULL
        """
        null_count = con.execute(query).fetchone()[0]

        if null_count > 0:
            raise ValueError(f"{dataset_name}: column '{column}' contains {null_count} null values")

        logger.info(f"[PASS] {dataset_name}: column '{column}' has no nulls")


def validate_non_negative_columns(
    con: duckdb.DuckDBPyConnection,
    file_path: str,
    dataset_name: str,
    columns: list[str]
) -> None:
    for column in columns:
        query = f"""
        SELECT COUNT(*) AS invalid_count
        FROM read_parquet('{file_path}')
        WHERE {column} < 0
        """
        invalid_count = con.execute(query).fetchone()[0]

        if invalid_count > 0:
            raise ValueError(f"{dataset_name}: column '{column}' contains {invalid_count} negative values")

        logger.info(f"[PASS] {dataset_name}: column '{column}' has no negative values")


def validate_positive_columns(
    con: duckdb.DuckDBPyConnection,
    file_path: str,
    dataset_name: str,
    columns: list[str]
) -> None:
    for column in columns:
        query = f"""
        SELECT COUNT(*) AS invalid_count
        FROM read_parquet('{file_path}')
        WHERE {column} <= 0
        """
        invalid_count = con.execute(query).fetchone()[0]

        if invalid_count > 0:
            raise ValueError(f"{dataset_name}: column '{column}' contains {invalid_count} non-positive values")

        logger.info(f"[PASS] {dataset_name}: column '{column}' contains only positive values")


def validate_transformed_dataset(con: duckdb.DuckDBPyConnection, file_path: Path) -> None:
    dataset_name = "Transformed dataset"
    required_columns = [
        "vendor_id",
        "pickup_datetime",
        "dropoff_datetime",
        "trip_date",
        "trip_duration_minutes",
        "trip_distance",
        "fare_amount",
        "total_amount",
    ]

    file_must_exist(file_path)
    validate_row_count(con, str(file_path), dataset_name)
    validate_required_columns(con, str(file_path), dataset_name, required_columns)
    validate_no_nulls_in_columns(
        con,
        str(file_path),
        dataset_name,
        ["pickup_datetime", "dropoff_datetime", "trip_date"]
    )
    validate_non_negative_columns(
        con,
        str(file_path),
        dataset_name,
        ["trip_distance", "fare_amount", "total_amount"]
    )
    validate_positive_columns(
        con,
        str(file_path),
        dataset_name,
        ["trip_duration_minutes"]
    )


def validate_daily_summary(con: duckdb.DuckDBPyConnection, file_path: Path) -> None:
    dataset_name = "Daily summary"
    required_columns = ["trip_date", "total_trips", "total_revenue"]

    file_must_exist(file_path)
    validate_row_count(con, str(file_path), dataset_name)
    validate_required_columns(con, str(file_path), dataset_name, required_columns)
    validate_no_nulls_in_columns(con, str(file_path), dataset_name, ["trip_date"])
    validate_positive_columns(con, str(file_path), dataset_name, ["total_trips"])
    validate_non_negative_columns(con, str(file_path), dataset_name, ["total_revenue"])


def validate_payment_summary(con: duckdb.DuckDBPyConnection, file_path: Path) -> None:
    dataset_name = "Payment summary"
    required_columns = ["payment_type", "total_trips", "total_revenue"]

    file_must_exist(file_path)
    validate_row_count(con, str(file_path), dataset_name)
    validate_required_columns(con, str(file_path), dataset_name, required_columns)
    validate_positive_columns(con, str(file_path), dataset_name, ["total_trips"])
    validate_non_negative_columns(con, str(file_path), dataset_name, ["total_revenue"])


def validate_monthly_summary(con: duckdb.DuckDBPyConnection, file_path: Path) -> None:
    dataset_name = "Monthly summary"
    required_columns = ["pickup_year", "pickup_month", "total_trips", "total_revenue"]

    file_must_exist(file_path)
    validate_row_count(con, str(file_path), dataset_name)
    validate_required_columns(con, str(file_path), dataset_name, required_columns)
    validate_positive_columns(con, str(file_path), dataset_name, ["total_trips"])
    validate_non_negative_columns(con, str(file_path), dataset_name, ["total_revenue"])


def run_validation() -> None:
    logger.info("Starting validation step")

    config = load_config()
    curated_dir = Path(config["paths"]["curated_data"])

    transformed_file = curated_dir / "yellow_taxi_transformed.parquet"
    daily_summary_file = curated_dir / config["outputs"]["daily_summary_file"]
    payment_summary_file = curated_dir / config["outputs"]["payment_summary_file"]
    monthly_summary_file = curated_dir / config["outputs"]["monthly_summary_file"]

    con = duckdb.connect()

    validate_transformed_dataset(con, transformed_file)
    validate_daily_summary(con, daily_summary_file)
    validate_payment_summary(con, payment_summary_file)
    validate_monthly_summary(con, monthly_summary_file)

    logger.info("Validation step completed successfully")


if __name__ == "__main__":
    run_validation()