import pandas as pd

from extract import load_sessions
from transform import transform_sessions


def cohort_retention(df: pd.DataFrame) -> pd.DataFrame:
    """Недельные когорты: доля пользователей, вернувшихся через N недель."""
    start = df["date"].min()
    last_full_week = ((df["date"].max() - start).days + 1) // 7 - 1

    u = df[["user_pseudo_id", "date"]].copy()
    u["week"] = (u["date"] - start).dt.days // 7
    u = u[u["week"] <= last_full_week]  # последняя неполная неделя искажает цифры

    u["cohort"] = u.groupby("user_pseudo_id")["week"].transform("min")
    u["week_n"] = u["week"] - u["cohort"]

    long = (
        u.groupby(["cohort", "week_n"])["user_pseudo_id"]
        .nunique()
        .reset_index(name="users")
    )
    sizes = long[long["week_n"] == 0].set_index("cohort")["users"]
    long["cohort_size"] = long["cohort"].map(sizes)
    long["retention"] = long["users"] / long["cohort_size"]
    long["cohort_start"] = start + pd.to_timedelta(long["cohort"] * 7, unit="D")
    return long


def rfm_table(df: pd.DataFrame) -> pd.DataFrame:
    """RFM по пользователям, у которых была хотя бы одна покупка."""
    buyers = df[df["purchase"] == 1]
    ref_date = df["date"].max() + pd.Timedelta(days=1)

    t = buyers.groupby("user_pseudo_id").agg(
        last_purchase=("date", "max"),
        frequency=("purchase", "sum"),  # число сессий с покупкой
        monetary=("revenue", "sum"),
    )
    t["recency"] = (ref_date - t["last_purchase"]).dt.days

    # rank(method="first") нужен, чтобы qcut не падал на повторяющихся значениях
    t["r_score"] = pd.qcut(
        t["recency"].rank(method="first"), 4, labels=[4, 3, 2, 1]
    ).astype(int)  # чем свежее покупка, тем выше балл
    t["f_score"] = pd.cut(
        t["frequency"], bins=[0, 1, 2, float("inf")], labels=[1, 2, 3]
    ).astype(int)
    t["m_score"] = pd.qcut(
        t["monetary"].rank(method="first"), 4, labels=[1, 2, 3, 4]
    ).astype(int)

    def segment(row) -> str:
        if row["r_score"] >= 3 and row["f_score"] >= 2:
            return "Repeat, recent"
        if row["r_score"] >= 3:
            return "One-time, recent"
        if row["f_score"] >= 2:
            return "Repeat, earlier"
        return "One-time, earlier"

    t["segment"] = t.apply(segment, axis=1)
    return t.reset_index()


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 30)

    sessions = transform_sessions(load_sessions())

    cohorts = cohort_retention(sessions)
    matrix = cohorts.pivot(index="cohort_start", columns="week_n", values="retention")
    sizes = cohorts[cohorts["week_n"] == 0].set_index("cohort_start")["cohort_size"]
    print("\n=== Размер когорт ===")
    print(sizes)
    print("\n=== Удержание по неделям ===")
    print(matrix.round(3))

    rfm = rfm_table(sessions)
    summary = (
        rfm.groupby("segment")
        .agg(users=("user_pseudo_id", "count"), revenue=("monetary", "sum"))
        .assign(
            avg_revenue=lambda t: t["revenue"] / t["users"],
            user_share=lambda t: t["users"] / t["users"].sum(),
            revenue_share=lambda t: t["revenue"] / t["revenue"].sum(),
        )
        .sort_values("revenue", ascending=False)
    )
    print("\n=== RFM-сегменты ===")
    print(summary.round(3))

    cohorts.to_parquet("data/cohorts.parquet", index=False)
    rfm.to_parquet("data/rfm.parquet", index=False)
