from src.ingest import run_ingestion
from src.transform import run_transformation
from src.load import run_load
from src.validate import run_validation
from src.utils import setup_logger


logger = setup_logger()


def main() -> None:
    logger.info("NYC Taxi ETL pipeline started")

    try:
        run_ingestion()
        run_transformation()
        run_load()
        run_validation()
        logger.info("NYC Taxi ETL pipeline completed successfully")
    except Exception as error:
        logger.exception(f"Pipeline failed: {error}")
        raise


if __name__ == "__main__":
    main()