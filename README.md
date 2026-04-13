# NYC Taxi ETL Pipeline

Production-style ETL pipeline using NYC TLC Yellow Taxi dataset.

## Architecture
raw → staging → curated

## Stack
- Python
- DuckDB
- Pandas
- PyArrow
- Git
- PowerShell

## Structure
data/raw → raw parquet files  
data/staging → cleaned data  
data/curated → final outputs  
src → ETL scripts  
config → configs  
tests → validation tests  