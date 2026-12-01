import pandas as pd
from scipy.stats import chi2_contingency
from statsmodels.stats.proportion import proportion_confint

from extract import load_sessions
from transform import transform_sessions

FUNNEL_STEPS = ["view_item", "add_to_cart", "begin_checkout", "purchase"]


def funnel(df: pd.DataFrame, by: str | None = None) -> pd.DataFrame:
    """Воронка: сколько сессий дошло до каждого шага и какая доля от предыдущего."""
    if by is None:
        counts = df[FUNNEL_STEPS].sum().to_frame().T
        counts.insert(0, "sessions", len(df))
    else:
        counts = df.groupby(by)[FUNNEL_STEPS].sum()
        counts.insert(0, "sessions", df.groupby(by).size())

    steps = ["sessions"] + FUNNEL_STEPS
    rates = pd.DataFrame(index=counts.index)
    for prev, cur in zip(steps[:-1], steps[1:]):
        rates[f"{prev}->{cur}"] = counts[cur] / counts[prev]
    rates["overall_cr"] = counts["purchase"] / counts["sessions"]
    return counts.join(rates)


def conversion_by(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Конверсия в покупку по сегментам с 95% доверительным интервалом."""
    g = df.groupby(col).agg(
        sessions=("session_id", "count"),
        purchases=("purchase", "sum"),
        revenue=("revenue", "sum"),
    )
    g["cr"] = g["purchases"] / g["sessions"]
    g["revenue_per_session"] = g["revenue"] / g["sessions"]
    low, high = proportion_confint(g["purchases"], g["sessions"], method="wilson")
    g["cr_low"] = low
    g["cr_high"] = high
    return g.sort_values("sessions", ascending=False)


def compare_two(df: pd.DataFrame, col: str, a: str, b: str) -> dict:
    """Хи-квадрат: различается ли конверсия между двумя сегментами."""
    sub = df[df[col].isin([a, b])]
    table = pd.crosstab(sub[col], sub["purchase"])
    chi2, p, _, _ = chi2_contingency(table)
    cr = sub.groupby(col)["purchase"].mean()
    return {
        "segment_a": a,
        "segment_b": b,
        "cr_a": cr[a],
        "cr_b": cr[b],
        "diff_pp": (cr[a] - cr[b]) * 100,
        "p_value": p,
    }


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 20)

    sessions = transform_sessions(load_sessions())

    print("\n=== Воронка (всего) ===")
    print(funnel(sessions))

    print("\n=== Воронка по каналам ===")
    print(funnel(sessions, by="channel"))

    print("\n=== Конверсия по каналам ===")
    print(conversion_by(sessions, "channel"))

    print("\n=== Конверсия по устройствам ===")
    print(conversion_by(sessions, "device"))

    print("\n=== Тест: desktop vs mobile ===")
    print(compare_two(sessions, "device", "desktop", "mobile"))

    print("\n=== Тест: Organic Search vs Paid Search ===")
    print(compare_two(sessions, "channel", "Organic Search", "Paid Search"))