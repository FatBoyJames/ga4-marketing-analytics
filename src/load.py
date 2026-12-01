import pandas as pd
from google.cloud import bigquery

from extract import DATASET, PROJECT_ID, get_client, load_sessions
from segments import cohort_retention, rfm_table
from transform import transform_sessions


def to_dates(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Приводит колонки к типу DATE, чтобы в BigQuery и Power BI это были даты, а не временные метки."""
    df = df.copy()
    for c in cols:
        df[c] = pd.to_datetime(df[c]).dt.date
    return df


def upload(df: pd.DataFrame, table: str) -> None:
    """Полностью перезаписывает таблицу в датасете marketing."""
    client = get_client()
    table_id = f"{PROJECT_ID}.{DATASET}.{table}"
    config = bigquery.LoadJobConfig(write_disposition="WRITE_TRUNCATE")
    client.load_table_from_dataframe(df, table_id, job_config=config).result()
    print(f"{table}: {client.get_table(table_id).num_rows} rows")


if __name__ == "__main__":
    sessions = transform_sessions(load_sessions())
    cohorts = cohort_retention(sessions)
    rfm = rfm_table(sessions)

    upload(to_dates(sessions, ["date"]), "sessions_clean")
    upload(to_dates(cohorts, ["cohort_start"]), "cohorts")
    upload(to_dates(rfm, ["last_purchase"]), "rfm")