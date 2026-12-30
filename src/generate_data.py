"""Generate synthetic data for a car-marketplace A/B test.

Scenario: a used-car listings site tests a new search ranking (treatment)
against the current one (control) for 21 days. Users are split 50/50 by a
hash of user_id. The new ranking raises dealer leads a little in most
markets and adds a novelty bump in the first days.

Outputs CSV files in data/raw: users, assignments, sessions, leads.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_USERS = 60_000
START = pd.Timestamp("2026-11-02")
DAYS = 21
OUT = Path(__file__).resolve().parents[1] / "data" / "raw"

MARKETS = ["IE", "UK", "DE", "ES"]
MARKET_P = [0.20, 0.45, 0.20, 0.15]
DEVICES = ["mobile", "desktop"]


def bucket(user_id: int, salt: str = "search_rank_v2") -> str:
    """Deterministic 50/50 split, the way most assignment services do it."""
    h = hashlib.md5(f"{salt}:{user_id}".encode()).hexdigest()
    return "treatment" if int(h, 16) % 100 < 50 else "control"


def main() -> None:
    rng = np.random.default_rng(SEED)
    OUT.mkdir(parents=True, exist_ok=True)

    users = pd.DataFrame({
        "user_id": np.arange(1, N_USERS + 1),
        "market": rng.choice(MARKETS, N_USERS, p=MARKET_P),
        "device": rng.choice(DEVICES, N_USERS, p=[0.68, 0.32]),
        "signup_date": START - pd.to_timedelta(rng.integers(0, 720, N_USERS), "D"),
    })
    # Each user has a stable buying intent. It drives activity before and
    # during the test, which is what makes CUPED useful.
    intent = rng.gamma(shape=1.5, scale=1 / 1.5, size=N_USERS)
    users["pre_sessions"] = rng.poisson(lam=np.where(users.device == "desktop", 4.0, 3.0) * intent)
    # Pre-period lead revenue (4 weeks before the test): the CUPED covariate.
    users["pre_lead_revenue_eur"] = rng.poisson(0.6 * intent ** 1.5) * 6.0

    users["variant"] = users.user_id.map(bucket)
    # First exposure: when the user first lands on search during the test.
    first_day = rng.integers(0, DAYS, N_USERS)
    users["first_exposure"] = START + pd.to_timedelta(first_day, "D")
    assignments = users[["user_id", "variant", "first_exposure"]].copy()

    # Sessions during the test.
    rows = []
    for u in users.itertuples(index=False):
        days_left = DAYS - (u.first_exposure - START).days
        lam = 0.15 * days_left * (1 + 0.25 * u.pre_sessions)
        n = rng.poisson(lam) + 1  # exposed users have at least one session
        days = rng.integers((u.first_exposure - START).days, DAYS, n)
        for d in days:
            rows.append((u.user_id, START + pd.Timedelta(days=int(d))))
    sessions = pd.DataFrame(rows, columns=["user_id", "session_date"])
    sessions.insert(0, "session_id", np.arange(1, len(sessions) + 1))
    users["intent"] = intent
    sessions = sessions.merge(users[["user_id", "variant", "market", "device", "intent"]], on="user_id")

    # Lead (dealer contact) per session. Base rate by device; treatment lift
    # of about 6% relative, a novelty bump in week 1, and no lift in DE.
    base = np.where(sessions.device == "desktop", 0.052, 0.038)
    day_n = (sessions.session_date - START).dt.days.to_numpy()
    lift = np.where(sessions.variant == "treatment", 1.06, 1.0)
    lift = np.where((sessions.variant == "treatment") & (day_n < 5), lift * 1.05, lift)
    lift = np.where((sessions.variant == "treatment") & (sessions.market == "DE"), 1.0, lift)
    p = np.clip(base * lift * sessions.intent.to_numpy() ** 1.5, 0, 0.9)
    has_lead = rng.random(len(sessions)) < p
    leads = sessions.loc[has_lead, ["session_id", "user_id", "session_date"]].copy()
    leads.insert(0, "lead_id", np.arange(1, len(leads) + 1))
    # Dealer pays per lead; value varies by listing price band.
    leads["lead_value_eur"] = rng.choice([4.0, 6.5, 9.0], len(leads), p=[0.5, 0.35, 0.15])

    users.drop(columns=["variant", "first_exposure", "intent"]).to_csv(OUT / "users.csv", index=False)
    assignments.to_csv(OUT / "assignments.csv", index=False)
    sessions[["session_id", "user_id", "session_date"]].to_csv(OUT / "sessions.csv", index=False)
    leads.to_csv(OUT / "leads.csv", index=False)
    print(f"users={len(users)} sessions={len(sessions)} leads={len(leads)}")


if __name__ == "__main__":
    main()
