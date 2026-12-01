from google.cloud import bigquery

PROJECT_ID = "ga4-marketing-portfolio"  # замени на свой ID, если он отличается
DATASET = "marketing"


def get_client() -> bigquery.Client:
    return bigquery.Client(project=PROJECT_ID)


def load_sessions():
    """Загружает таблицу сессий из BigQuery в DataFrame."""
    client = get_client()
    query = f"SELECT * FROM `{PROJECT_ID}.{DATASET}.sessions`"
    return client.query(query).to_dataframe()


if __name__ == "__main__":
    df = load_sessions()
    print(df.shape)
    print(df.head())