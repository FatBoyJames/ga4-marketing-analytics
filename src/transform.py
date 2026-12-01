import pandas as pd

from extract import load_sessions

MASKED = {"<other>", "(data deleted)"}
INTERNAL_SOURCES = {"shop.googlemerchandisestore.com"}


def classify_channel(source, medium) -> str:
    """Сворачивает source / medium в маркетинговый канал."""
    s = "" if pd.isna(source) else str(source).lower()
    m = "" if pd.isna(medium) else str(medium).lower()

    if s in INTERNAL_SOURCES and m == "referral":
        return "Internal Referral"
    if s == "(direct)" and m in ("(none)", "(not set)"):
        return "Direct"
    if m == "organic":
        return "Organic Search"
    if m in ("cpc", "ppc", "paidsearch"):
        return "Paid Search"
    if m == "referral":
        return "Referral"
    if m == "email":
        return "Email"
    if s in MASKED or m in MASKED:
        return "Unknown"
    return "Other"


def transform_sessions(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["channel"] = [
        classify_channel(s, m) for s, m in zip(df["source"], df["medium"])
    ]
    df["device"] = df["device"].fillna("unknown")
    df["country"] = df["country"].fillna("unknown")
    return df


if __name__ == "__main__":
    sessions = transform_sessions(load_sessions())

    summary = (
        sessions.groupby("channel")
        .agg(
            sessions=("session_id", "count"),
            orders=("orders", "sum"),
            revenue=("revenue", "sum"),
        )
        .assign(
            cr=lambda t: t["orders"] / t["sessions"],
            share=lambda t: t["sessions"] / t["sessions"].sum(),
        )
        .sort_values("sessions", ascending=False)
    )
    print(summary)

    sessions.to_parquet("data/sessions_clean.parquet", index=False)