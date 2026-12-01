"""
FairDeal AI - F&I Compliance & Fairness Auditor
Synthetic Dataset Generator

Generates an internally consistent, multi-table synthetic automotive dealership
Finance & Insurance (F&I) dataset for evaluating:
1. Rule-Based Compliance Engine
2. ML-Based Anomaly Detection Engine
3. Fairness Analytics Engine & Fairness What-If Simulator

All records, stores, advisors, providers, and dealership policies are strictly
fictional and intended solely for synthetic demonstration and testing.
"""

from __future__ import annotations

import os
import random
from datetime import date, datetime, timedelta, timezone
from typing import Any

import numpy as np
import pandas as pd

try:
    from faker import Faker
except ImportError:
    Faker = None


SEED = 42
OUTPUT_DIR = "fairdeal_dataset"

START_DATE = date(2025, 10, 1)
END_DATE = date(2026, 11, 30)  # 14 complete calendar months
PERFORMANCE_PERIOD = "2025-10 to 2026-11"

PRODUCT_CATEGORIES = [
    "Extended Warranty",
    "GAP Insurance",
    "Tire and Wheel Protection",
    "Maintenance Plan",
    "Vehicle Protection Package",
]

# Product catalog mapping product_id -> canonical attributes
PRODUCT_CATALOG: list[dict[str, Any]] = [
    {"product_id": "PROD001", "product_type": "Extended Warranty", "product_category": "Extended Warranty", "coverage_level": "Basic", "default_term": 36, "provider": "Aegis Auto Protection", "base_cost_ratio": 0.52},
    {"product_id": "PROD002", "product_type": "Extended Warranty", "product_category": "Extended Warranty", "coverage_level": "Standard", "default_term": 48, "provider": "Aegis Auto Protection", "base_cost_ratio": 0.54},
    {"product_id": "PROD003", "product_type": "Extended Warranty", "product_category": "Extended Warranty", "coverage_level": "Premium", "default_term": 72, "provider": "Vanguard Shield Corp", "base_cost_ratio": 0.56},
    {"product_id": "PROD004", "product_type": "GAP Insurance", "product_category": "GAP Insurance", "coverage_level": "Standard", "default_term": 60, "provider": "Apex Mobility Assurance", "base_cost_ratio": 0.46},
    {"product_id": "PROD005", "product_type": "GAP Insurance", "product_category": "GAP Insurance", "coverage_level": "Premium", "default_term": 72, "provider": "Apex Mobility Assurance", "base_cost_ratio": 0.48},
    {"product_id": "PROD006", "product_type": "Tire and Wheel Protection", "product_category": "Tire and Wheel Protection", "coverage_level": "Standard", "default_term": 36, "provider": "Keystone Vehicle Care", "base_cost_ratio": 0.48},
    {"product_id": "PROD007", "product_type": "Tire and Wheel Protection", "product_category": "Tire and Wheel Protection", "coverage_level": "Premium", "default_term": 60, "provider": "Keystone Vehicle Care", "base_cost_ratio": 0.50},
    {"product_id": "PROD008", "product_type": "Maintenance Plan", "product_category": "Maintenance Plan", "coverage_level": "Basic", "default_term": 24, "provider": "Crestline F&I Services", "base_cost_ratio": 0.58},
    {"product_id": "PROD009", "product_type": "Maintenance Plan", "product_category": "Maintenance Plan", "coverage_level": "Standard", "default_term": 36, "provider": "Crestline F&I Services", "base_cost_ratio": 0.57},
    {"product_id": "PROD010", "product_type": "Maintenance Plan", "product_category": "Maintenance Plan", "coverage_level": "Premium", "default_term": 60, "provider": "Crestline F&I Services", "base_cost_ratio": 0.55},
    {"product_id": "PROD011", "product_type": "Vehicle Protection Package", "product_category": "Vehicle Protection Package", "coverage_level": "Standard", "default_term": 36, "provider": "Vanguard Shield Corp", "base_cost_ratio": 0.45},
    {"product_id": "PROD012", "product_type": "Vehicle Protection Package", "product_category": "Vehicle Protection Package", "coverage_level": "Premium", "default_term": 60, "provider": "Vanguard Shield Corp", "base_cost_ratio": 0.47},
]

VEHICLE_CATALOG: dict[str, list[tuple[str, str, tuple[int, int]]]] = {
    "Sedan": [
        ("Toyota", "Camry", (26500, 36500)),
        ("Honda", "Accord", (27000, 37500)),
        ("Hyundai", "Sonata", (25000, 34000)),
        ("Subaru", "Legacy", (24500, 33000)),
    ],
    "SUV": [
        ("Toyota", "RAV4", (30000, 42000)),
        ("Honda", "CR-V", (31000, 43000)),
        ("Ford", "Explorer", (36000, 52000)),
        ("Jeep", "Grand Cherokee", (39000, 56000)),
    ],
    "Truck": [
        ("Ford", "F-150", (38000, 62000)),
        ("Chevrolet", "Silverado 1500", (37500, 61000)),
        ("Toyota", "Tacoma", (33000, 48000)),
    ],
    "Luxury": [
        ("BMW", "X5", (58000, 82000)),
        ("Mercedes-Benz", "GLC 300", (51000, 72000)),
        ("BMW", "330i", (45000, 60000)),
    ],
    "EV/Hybrid": [
        ("Hyundai", "Ioniq 5", (41000, 55000)),
        ("Kia", "EV6", (42000, 57000)),
        ("Toyota", "Prius Prime", (32000, 41000)),
    ],
}

# Fallback name pools if Faker is unavailable
FIRST_NAMES = [
    "Elena", "Marcus", "Priya", "Daniel", "Sofia", "Liam", "Hannah", "Carlos",
    "Nadia", "owen", "Rachel", "Victor", "Claire", "Derek", "Amara", "Trevor",
    "Meera", "Ethan", "Vanessa", "Julian", "Nina", "Garrett", "Tessa", "Sanjay",
    "Lauren", "Kevin", "Maya", "Brandon", "Cynthia", "Devon",
]
LAST_NAMES = [
    "Mercer", "Patel", "Alvarez", "Chen", "Kowalski", "Brooks", "Nair", "Gomez",
    "Sato", "Whitaker", "Holloway", "Reyes", "Keller", "Okafor", "Lindqvist",
    "Morales", "Benson", "Chatterjee", "Delgado", "Fletcher", "Harmon", "Ibrahim",
    "Jensen", "Kim", "Lawson",
]


def set_seeds(seed: int = SEED) -> tuple[random.Random, np.random.Generator, Any]:
    """Initialize deterministic RNG instances across random, numpy, and Faker."""
    random.seed(seed)
    np.random.seed(seed)
    py_rng = random.Random(seed)
    np_rng = np.random.default_rng(seed)
    faker_inst = Faker("en_US") if Faker is not None else None
    if faker_inst is not None:
        Faker.seed(seed)
    return py_rng, np_rng, faker_inst


def generate_stores() -> pd.DataFrame:
    """Create the 5 fictional dealership stores across 3 regions."""
    stores = [
        {
            "store_id": "STORE001",
            "store_name": "Summit Valley Auto Mall",
            "region": "West",
            "state": "CA",
            "dealership_type": "Franchise",
            "store_size": "Large",
            "opening_date": "2014-05-12",
            "monthly_transaction_capacity": 120,
            "active_status": True,
        },
        {
            "store_id": "STORE002",
            "store_name": "Pacific Crest Motors",
            "region": "West",
            "state": "WA",
            "dealership_type": "Multi-Brand",
            "store_size": "Medium",
            "opening_date": "2017-09-01",
            "monthly_transaction_capacity": 95,
            "active_status": True,
        },
        {
            "store_id": "STORE003",
            "store_name": "Heartland Premier Auto",
            "region": "Midwest",
            "state": "IL",
            "dealership_type": "Franchise",
            "store_size": "Large",
            "opening_date": "2012-03-19",
            "monthly_transaction_capacity": 115,
            "active_status": True,
        },
        {
            "store_id": "STORE004",
            "store_name": "Great Lakes Auto Group",
            "region": "Midwest",
            "state": "OH",
            "dealership_type": "Multi-Brand",
            "store_size": "Medium",
            "opening_date": "2019-06-15",
            "monthly_transaction_capacity": 90,
            "active_status": True,
        },
        {
            "store_id": "STORE005",
            "store_name": "Lone Star Horizon Motors",
            "region": "South",
            "state": "TX",
            "dealership_type": "Luxury Franchise",
            "store_size": "Small",
            "opening_date": "2021-02-08",
            "monthly_transaction_capacity": 70,
            "active_status": True,
        },
    ]
    return pd.DataFrame(stores)


def generate_advisors(
    stores_df: pd.DataFrame, py_rng: random.Random, faker_inst: Any
) -> pd.DataFrame:
    """Create 25 fictional F&I advisors (5 per store)."""
    used_names: set[str] = set()
    advisors: list[dict[str, Any]] = []
    roles = [
        "Senior F&I Manager",
        "F&I Advisor",
        "F&I Advisor",
        "F&I Specialist",
        "F&I Specialist",
    ]

    adv_idx = 1
    for _, store in stores_df.iterrows():
        for slot in range(5):
            while True:
                if faker_inst is not None:
                    candidate = faker_inst.name()
                else:
                    first = FIRST_NAMES[(adv_idx * 3 + slot) % len(FIRST_NAMES)].capitalize()
                    last = LAST_NAMES[(adv_idx * 7 + slot) % len(LAST_NAMES)]
                    candidate = f"{first} {last}"
                if candidate not in used_names:
                    used_names.add(candidate)
                    break
                adv_idx_salt = py_rng.randint(0, len(LAST_NAMES) - 1)
                candidate = f"{FIRST_NAMES[adv_idx % len(FIRST_NAMES)].capitalize()} {LAST_NAMES[adv_idx_salt]}"
                if candidate not in used_names:
                    used_names.add(candidate)
                    break

            exp_years = py_rng.randint(6, 14) if slot == 0 else py_rng.randint(1, 9)
            join_year = 2025 - exp_years
            join_month = py_rng.randint(1, 9)
            join_day = py_rng.randint(1, 28)
            joining_dt = date(join_year, join_month, join_day)

            # One advisor intentionally has incomplete/lapsed compliance training for audit realism
            training_done = not (adv_idx == 24)
            training_dt = (
                (date(2025, 1, 15) + timedelta(days=py_rng.randint(0, 240))).isoformat()
                if training_done
                else None
            )

            advisors.append(
                {
                    "advisor_id": f"ADV{adv_idx:03d}",
                    "advisor_name": candidate,
                    "store_id": store["store_id"],
                    "region": store["region"],
                    "experience_years": exp_years,
                    "joining_date": joining_dt.isoformat(),
                    "employment_status": "Active",
                    "advisor_role": roles[slot],
                    "assigned_department": "Finance & Insurance",
                    "training_completed": training_done,
                    "compliance_training_date": training_dt,
                    "performance_period": PERFORMANCE_PERIOD,
                }
            )
            adv_idx += 1

    return pd.DataFrame(advisors)


def generate_customers(
    n_customers: int, stores_df: pd.DataFrame, py_rng: random.Random
) -> pd.DataFrame:
    """Create fictional customer profiles without sensitive PII or protected attributes."""
    segments = [
        "Standard Retail",
        "Value-Focused",
        "Commuter",
        "Premium Enthusiast",
        "Commercial Fleet",
    ]
    seg_weights = [0.34, 0.25, 0.18, 0.15, 0.08]
    regions = stores_df["region"].unique().tolist()

    rows: list[dict[str, Any]] = []
    for i in range(1, n_customers + 1):
        segment = py_rng.choices(segments, weights=seg_weights, k=1)[0]
        cust_type = "Business" if (segment == "Commercial Fleet" or py_rng.random() < 0.06) else "Individual"
        is_returning = py_rng.random() < 0.18
        is_first_time = False if is_returning else (py_rng.random() < 0.28)
        rel_duration = py_rng.randint(12, 96) if is_returning else 0
        cust_region = py_rng.choices(regions, weights=[0.40, 0.40, 0.20], k=1)[0]

        rows.append(
            {
                "customer_id": f"CUST{i:06d}",
                "customer_segment": segment,
                "customer_type": cust_type,
                "customer_relationship_duration": rel_duration,
                "first_time_buyer": is_first_time,
                "returning_customer": is_returning,
                "customer_region": cust_region,
            }
        )
    return pd.DataFrame(rows)


def generate_policies(stores_df: pd.DataFrame) -> pd.DataFrame:
    """
    Create synthetic demonstration policies across all 5 stores, 5 product types,
    and 2 non-overlapping effective date versions covering 2025-10-01 to 2026-11-30.
    """
    base_specs = {
        "Extended Warranty": {
            "min": 1100.00,
            "threshold": 3250.00,
            "max": 3650.00,
            "eligibility_rule": "vehicle_age_years <= 8 AND vehicle_condition in ['New','Certified Pre-Owned','Used']",
            "cancellation_rule": "Synthetic demo rule: Full refund within 30 days; prorated refund after 30 days minus $50.00 admin fee.",
            "consent_req": True,
            "disclosure_req_v1": True,
            "disclosure_req_v2": True,
            "approval_req_v1": True,
            "approval_req_v2": True,
        },
        "GAP Insurance": {
            "min": 450.00,
            "threshold": 1020.00,
            "max": 1180.00,
            "eligibility_rule": "financing_type in ['Loan','Lease'] AND ltv_ratio >= 0.70",
            "cancellation_rule": "Synthetic demo rule: Full refund within 30 days; pro-rata daily refund thereafter.",
            "consent_req": True,
            "disclosure_req_v1": True,
            "disclosure_req_v2": True,
            "approval_req_v1": True,
            "approval_req_v2": True,
        },
        "Tire and Wheel Protection": {
            "min": 380.00,
            "threshold": 920.00,
            "max": 1060.00,
            "eligibility_rule": "vehicle_year >= 2019",
            "cancellation_rule": "Synthetic demo rule: Full refund within 30 days if no claims; prorated thereafter.",
            "consent_req": True,
            "disclosure_req_v1": True,
            "disclosure_req_v2": True,
            "approval_req_v1": True,
            "approval_req_v2": True,
        },
        "Maintenance Plan": {
            "min": 420.00,
            "threshold": 1180.00,
            "max": 1320.00,
            "eligibility_rule": "vehicle_year >= 2018",
            "cancellation_rule": "Synthetic demo rule: Unused service credit refund within 60 days.",
            "consent_req": True,
            # Intentionally False in v1 so missing disclosure under v1 is NOT flagged as a violation
            "disclosure_req_v1": False,
            "disclosure_req_v2": True,
            "approval_req_v1": False,
            "approval_req_v2": True,
        },
        "Vehicle Protection Package": {
            "min": 420.00,
            "threshold": 1040.00,
            "max": 1180.00,
            "eligibility_rule": "vehicle_condition in ['New','Certified Pre-Owned']",
            "cancellation_rule": "Synthetic demo rule: Non-cancellable after chemical application except 14-day rescission.",
            "consent_req": True,
            "disclosure_req_v1": True,
            "disclosure_req_v2": True,
            "approval_req_v1": True,
            "approval_req_v2": True,
        },
    }

    store_multipliers = {
        "STORE001": 1.03,
        "STORE002": 1.00,
        "STORE003": 0.98,
        "STORE004": 0.97,
        "STORE005": 1.05,
    }

    versions = [
        ("v1.0", "2025-10-01", "2026-03-31", 1.00, "Superseded"),
        ("v2.0", "2026-04-01", "2026-11-30", 1.04, "Active"),
    ]

    rows: list[dict[str, Any]] = []
    pol_idx = 1
    for _, store in stores_df.iterrows():
        sid = store["store_id"]
        s_mult = store_multipliers[sid]
        for ptype in PRODUCT_CATEGORIES:
            spec = base_specs[ptype]
            for ver, eff_from, eff_to, v_mult, status in versions:
                mult = s_mult * v_mult
                min_p = round(spec["min"] * mult, 2)
                thr_p = round(spec["threshold"] * mult, 2)
                max_p = round(spec["max"] * mult, 2)
                disc_req = spec["disclosure_req_v1"] if ver == "v1.0" else spec["disclosure_req_v2"]
                appr_req = spec["approval_req_v1"] if ver == "v1.0" else spec["approval_req_v2"]

                rows.append(
                    {
                        "policy_id": f"POL{pol_idx:03d}",
                        "policy_name": f"Synthetic Demo Policy - {ptype} - {sid} {ver}",
                        "policy_category": "Pricing, Eligibility & Compliance",
                        "store_id": sid,
                        "product_type": ptype,
                        "effective_from": eff_from,
                        "effective_to": eff_to,
                        "policy_version": ver,
                        "minimum_price": min_p,
                        "maximum_price": max_p,
                        "approved_price_range": f"{min_p:.2f}-{max_p:.2f}",
                        "approval_required": appr_req,
                        "approval_threshold": thr_p,
                        "consent_required": spec["consent_req"],
                        "disclosure_required": disc_req,
                        "eligibility_rule": spec["eligibility_rule"],
                        "cancellation_rule": spec["cancellation_rule"],
                        "policy_status": status,
                    }
                )
                pol_idx += 1

    return pd.DataFrame(rows)


def build_policy_lookup(policies_df: pd.DataFrame) -> dict[tuple[str, str], list[dict[str, Any]]]:
    """Index policies by (store_id, product_type) for fast effective-date lookup."""
    lookup: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for _, row in policies_df.iterrows():
        key = (row["store_id"], row["product_type"])
        lookup.setdefault(key, []).append(row.to_dict())
    return lookup


def get_applicable_policy(
    policy_lookup: dict[tuple[str, str], list[dict[str, Any]]],
    store_id: str,
    product_type: str,
    txn_date: str,
) -> dict[str, Any]:
    """Return the unique policy active for (store_id, product_type, txn_date)."""
    candidates = policy_lookup[(store_id, product_type)]
    for pol in candidates:
        if pol["effective_from"] <= txn_date <= pol["effective_to"]:
            return pol
    raise ValueError(f"No policy found for {store_id}, {product_type}, {txn_date}")


def evaluate_eligibility(txn: dict[str, Any], product_type: str) -> tuple[str, str]:
    """Evaluate deterministic synthetic eligibility rules from transaction attributes."""
    txn_year = int(txn["transaction_date"][:4])
    veh_age = max(0, txn_year - int(txn["vehicle_year"]))
    cond = txn["vehicle_condition"]
    fin = txn["financing_type"]
    vprice = float(txn["vehicle_price"])
    ltv = float(txn["loan_amount"]) / vprice if vprice > 0 else 0.0

    if product_type == "Extended Warranty":
        if veh_age <= 8:
            return "Eligible", "Vehicle age within 8-year warranty limit"
        return "Ineligible", f"Vehicle age ({veh_age} years) exceeds 8-year warranty policy limit"

    if product_type == "GAP Insurance":
        if fin in ("Loan", "Lease") and ltv >= 0.70:
            return "Eligible", f"Financed ({fin}) with LTV {ltv:.2f} >= 0.70 threshold"
        if fin == "Cash":
            return "Ineligible", "Cash transaction not eligible for GAP coverage"
        return "Ineligible", f"LTV ratio ({ltv:.2f}) below 0.70 GAP policy minimum"

    if product_type == "Tire and Wheel Protection":
        if int(txn["vehicle_year"]) >= 2019:
            return "Eligible", "Vehicle model year meets 2019+ road-hazard criteria"
        return "Ineligible", f"Vehicle year {txn['vehicle_year']} below 2019 minimum model year"

    if product_type == "Maintenance Plan":
        if int(txn["vehicle_year"]) >= 2018:
            return "Eligible", "Vehicle model year meets 2018+ maintenance coverage criteria"
        return "Ineligible", f"Vehicle year {txn['vehicle_year']} below 2018 minimum model year"

    if product_type == "Vehicle Protection Package":
        if cond in ("New", "Certified Pre-Owned"):
            return "Eligible", f"{cond} vehicle eligible for appearance protection"
        return "Ineligible", "Used (non-CPO) vehicle ineligible for Vehicle Protection Package"

    return "Eligible", "Standard eligibility"


def generate_transactions(
    n_txns: int,
    stores_df: pd.DataFrame,
    advisors_df: pd.DataFrame,
    customers_df: pd.DataFrame,
    py_rng: random.Random,
) -> pd.DataFrame:
    """Generate 5,000 realistic vehicle purchase transactions over 14 months."""
    store_map = stores_df.set_index("store_id").to_dict("index")
    store_advisors = advisors_df.groupby("store_id")["advisor_id"].apply(list).to_dict()
    cust_ids = customers_df["customer_id"].tolist()
    cust_region_map = customers_df.set_index("customer_id").to_dict("index")

    # Store weights proportional to monthly_transaction_capacity
    store_ids = stores_df["store_id"].tolist()
    store_weights = stores_df["monthly_transaction_capacity"].tolist()

    total_days = (END_DATE - START_DATE).days
    cat_choices = ["Sedan", "SUV", "Truck", "Luxury", "EV/Hybrid"]
    cat_weights = [0.28, 0.34, 0.18, 0.12, 0.08]

    # Map customers by region for realistic regional alignment (~88% same region)
    cust_by_region: dict[str, list[str]] = {}
    for cid, cinfo in cust_region_map.items():
        cust_by_region.setdefault(cinfo["customer_region"], []).append(cid)

    # Track customer purchase counts so returning customers are consistent
    returning_custs = [
        cid for cid, cinfo in cust_region_map.items() if cinfo["returning_customer"]
    ]
    non_ret_custs = [
        cid for cid, cinfo in cust_region_map.items() if not cinfo["returning_customer"]
    ]

    # Pre-assign customer IDs to transactions so returning customers can repeat naturally
    assigned_cust_ids: list[str] = []
    # Guarantee every non-returning customer has at most 1 transaction, returning can have 1-2
    pool = non_ret_custs + returning_custs + py_rng.sample(returning_custs, k=min(len(returning_custs), max(0, n_txns - len(cust_ids))))
    while len(pool) < n_txns:
        pool.append(py_rng.choice(returning_custs))
    pool = pool[:n_txns]
    py_rng.shuffle(pool)
    assigned_cust_ids = pool

    rows: list[dict[str, Any]] = []
    for idx in range(1, n_txns + 1):
        cust_id = assigned_cust_ids[idx - 1]
        cinfo = cust_region_map[cust_id]
        cust_seg = cinfo["customer_segment"]

        # Choose store matching customer's region ~85% of the time
        if py_rng.random() < 0.85:
            reg_stores = [s for s in store_ids if store_map[s]["region"] == cinfo["customer_region"]]
            reg_weights = [store_map[s]["monthly_transaction_capacity"] for s in reg_stores]
            sid = py_rng.choices(reg_stores, weights=reg_weights, k=1)[0]
        else:
            sid = py_rng.choices(store_ids, weights=store_weights, k=1)[0]

        sinfo = store_map[sid]
        adv_id = py_rng.choice(store_advisors[sid])

        # Date & business-hours time
        dt = START_DATE + timedelta(days=py_rng.randint(0, total_days))
        hour = py_rng.randint(9, 19)
        minute = py_rng.randint(0, 59)
        second = py_rng.randint(0, 59)
        t_time = f"{hour:02d}:{minute:02d}:{second:02d}"

        # Vehicle attributes
        if cust_seg == "Commercial Fleet":
            v_cat = py_rng.choices(["Truck", "SUV", "Sedan"], weights=[0.55, 0.30, 0.15], k=1)[0]
        elif cust_seg == "Premium Enthusiast":
            v_cat = py_rng.choices(["Luxury", "SUV", "EV/Hybrid", "Sedan"], weights=[0.42, 0.30, 0.18, 0.10], k=1)[0]
        else:
            v_cat = py_rng.choices(cat_choices, weights=cat_weights, k=1)[0]

        # Intentionally keep STORE005 + EV/Hybrid + Lease very rare (~6 txns) for small-sample fairness test
        if sid == "STORE005" and v_cat == "EV/Hybrid" and py_rng.random() < 0.60:
            v_cat = "SUV"

        make, model, (p_low, p_high) = py_rng.choice(VEHICLE_CATALOG[v_cat])

        cond = py_rng.choices(
            ["New", "Certified Pre-Owned", "Used"], weights=[0.54, 0.24, 0.22], k=1
        )[0]
        if cond == "New":
            v_year = py_rng.choices([2025, 2026], weights=[0.38, 0.62], k=1)[0]
            cond_factor = py_rng.uniform(0.95, 1.08)
        elif cond == "Certified Pre-Owned":
            v_year = py_rng.randint(2021, 2024)
            cond_factor = py_rng.uniform(0.72, 0.88)
        else:
            v_year = py_rng.randint(2015, 2023)
            age_penalty = max(0.45, 0.80 - 0.045 * (2025 - v_year))
            cond_factor = age_penalty * py_rng.uniform(0.92, 1.05)

        base_veh_price = py_rng.uniform(p_low, p_high)
        vehicle_price = round(base_veh_price * cond_factor, 2)

        # Financing attributes
        if cond == "New":
            fin_type = py_rng.choices(["Loan", "Lease", "Cash"], weights=[0.64, 0.24, 0.12], k=1)[0]
        elif cond == "Certified Pre-Owned":
            fin_type = py_rng.choices(["Loan", "Lease", "Cash"], weights=[0.74, 0.10, 0.16], k=1)[0]
        else:
            fin_type = py_rng.choices(["Loan", "Cash"], weights=[0.78, 0.22], k=1)[0]

        # Keep STORE005 + EV/Hybrid + Lease tiny (<10 rows)
        if sid == "STORE005" and v_cat == "EV/Hybrid" and fin_type == "Lease" and py_rng.random() < 0.5:
            fin_type = "Loan"

        if fin_type == "Cash":
            down_payment = vehicle_price
            loan_amount = 0.00
            loan_term = 0
            interest_rate = 0.00
        elif fin_type == "Lease":
            down_pct = py_rng.uniform(0.05, 0.18)
            down_payment = round(vehicle_price * down_pct, 2)
            loan_amount = round(vehicle_price - down_payment, 2)
            loan_term = py_rng.choice([24, 36, 48])
            interest_rate = round(py_rng.uniform(3.20, 6.80), 2)
        else:
            # ~14% of loans have high down payment (>= 32%) creating LTV < 0.70 (GAP ineligible)
            if py_rng.random() < 0.14:
                down_pct = py_rng.uniform(0.32, 0.50)
            else:
                down_pct = py_rng.uniform(0.05, 0.25)
            down_payment = round(vehicle_price * down_pct, 2)
            loan_amount = round(vehicle_price - down_payment, 2)
            loan_term = py_rng.choices([36, 48, 60, 72, 84], weights=[0.10, 0.20, 0.38, 0.24, 0.08], k=1)[0]
            base_rate = 4.20 if cond == "New" else (5.60 if cond == "Certified Pre-Owned" else 7.40)
            interest_rate = round(base_rate + py_rng.uniform(0.00, 3.80), 2)

        # Status: 97.5% Completed, 1.0% Pending, 1.5% Cancelled
        txn_status = py_rng.choices(
            ["Completed", "Pending", "Cancelled"], weights=[0.975, 0.010, 0.015], k=1
        )[0]

        rows.append(
            {
                "transaction_id": f"TXN{idx:06d}",
                "customer_id": cust_id,
                "transaction_date": dt.isoformat(),
                "transaction_time": t_time,
                "store_id": sid,
                "advisor_id": adv_id,
                "vehicle_id": f"VEH{idx:06d}",
                "vehicle_make": make,
                "vehicle_model": model,
                "vehicle_year": v_year,
                "vehicle_category": v_cat,
                "vehicle_condition": cond,
                "vehicle_price": vehicle_price,
                "down_payment": down_payment,
                "financing_type": fin_type,
                "loan_amount": loan_amount,
                "loan_term_months": loan_term,
                "interest_rate": interest_rate,
                "transaction_status": txn_status,
                "state": sinfo["state"],
                "region": sinfo["region"],
                "currency": "USD",
            }
        )

    df = pd.DataFrame(rows)
    df = df.sort_values(["transaction_date", "transaction_time", "transaction_id"]).reset_index(drop=True)
    # Re-assign sequential transaction_id after chronological ordering for clean reading
    df["transaction_id"] = [f"TXN{i:06d}" for i in range(1, len(df) + 1)]
    df["vehicle_id"] = [f"VEH{i:06d}" for i in range(1, len(df) + 1)]
    return df


def compute_normal_product_price(
    product_info: dict[str, Any],
    txn: dict[str, Any],
    policy: dict[str, Any],
    py_rng: random.Random,
) -> tuple[float, float, int]:
    """
    Compute a realistic, policy-compliant product price and base cost
    reflecting legitimate variation by coverage_level, term, and vehicle category.
    """
    ptype = product_info["product_type"]
    level = product_info["coverage_level"]
    term = product_info["default_term"]

    # Allow legitimate term variations for Extended Warranty & Maintenance Plan
    if ptype == "Extended Warranty":
        if level == "Basic":
            term = py_rng.choice([24, 36])
            base_mid = 1480.0 + (term - 24) * 18.0
        elif level == "Standard":
            term = py_rng.choice([36, 48, 60])
            base_mid = 1980.0 + (term - 36) * 16.0
        else:  # Premium
            term = py_rng.choice([60, 72])
            base_mid = 2720.0 + (term - 60) * 20.0
    elif ptype == "GAP Insurance":
        term = py_rng.choice([48, 60]) if level == "Standard" else py_rng.choice([60, 72])
        base_mid = 680.0 + (term - 48) * 4.5 + (140.0 if level == "Premium" else 0.0)
    elif ptype == "Tire and Wheel Protection":
        term = py_rng.choice([24, 36]) if level == "Standard" else py_rng.choice([48, 60])
        base_mid = 540.0 + (term - 24) * 5.0 + (120.0 if level == "Premium" else 0.0)
    elif ptype == "Maintenance Plan":
        if level == "Basic":
            term = py_rng.choice([12, 24])
            base_mid = 560.0 + (term - 12) * 8.0
        elif level == "Standard":
            term = py_rng.choice([24, 36])
            base_mid = 760.0 + (term - 24) * 10.0
        else:
            term = py_rng.choice([48, 60])
            base_mid = 1010.0 + (term - 48) * 8.0
    else:  # Vehicle Protection Package
        term = py_rng.choice([36, 48]) if level == "Standard" else py_rng.choice([60, 72])
        base_mid = 620.0 + (term - 36) * 5.5 + (150.0 if level == "Premium" else 0.0)

    # Legitimate vehicle category adjustment (Luxury/EV higher repair/part costs)
    cat_mult = {
        "Sedan": 0.96,
        "SUV": 1.00,
        "Truck": 1.03,
        "Luxury": 1.12,
        "EV/Hybrid": 1.06,
    }[txn["vehicle_category"]]

    # Policy version adjustment (~4% higher in v2.0)
    ver_mult = 1.04 if policy["policy_version"] == "v2.0" else 1.00
    raw_price = base_mid * cat_mult * ver_mult * py_rng.uniform(0.95, 1.05)

    # Keep normal prices comfortably inside [minimum_price, approval_threshold]
    low_bound = float(policy["minimum_price"]) * 1.03
    high_bound = float(policy["approval_threshold"]) * 0.96
    price = round(min(max(raw_price, low_bound), high_bound), 2)
    base_cost = round(price * product_info["base_cost_ratio"] * py_rng.uniform(0.96, 1.04), 2)
    return price, base_cost, term


def build_datasets(
    py_rng: random.Random, np_rng: np.random.Generator, faker_inst: Any
) -> dict[str, pd.DataFrame]:
    """Generate all interconnected FairDeal AI datasets and ground-truth labels."""
    stores_df = generate_stores()
    advisors_df = generate_advisors(stores_df, py_rng, faker_inst)
    customers_df = generate_customers(4400, stores_df, py_rng)
    policies_df = generate_policies(stores_df)
    policy_lookup = build_policy_lookup(policies_df)

    transactions_df = generate_transactions(5000, stores_df, advisors_df, customers_df, py_rng)

    # Lookup maps for fast generation
    cust_map = customers_df.set_index("customer_id").to_dict("index")
    catalog_by_type: dict[str, list[dict[str, Any]]] = {}
    for item in PRODUCT_CATALOG:
        catalog_by_type.setdefault(item["product_type"], []).append(item)

    store_managers = {f"STORE{i:03d}": f"MGR{i:03d}" for i in range(1, 6)}

    tp_rows: list[dict[str, Any]] = []
    consent_rows: list[dict[str, Any]] = []
    exception_rows: list[dict[str, Any]] = []
    gt_rows: list[dict[str, Any]] = []

    # Track internal metadata alongside tp_rows for targeted anomaly injection
    tp_meta: list[dict[str, Any]] = []

    txp_idx = 1
    cns_idx = 1
    exc_idx = 1
    gt_idx = 1

    def next_cns_id() -> str:
        nonlocal cns_idx
        val = f"CNS{cns_idx:06d}"
        cns_idx += 1
        return val

    def next_exc_id() -> str:
        nonlocal exc_idx
        val = f"EXC{exc_idx:06d}"
        exc_idx += 1
        return val

    def add_gt(
        txn_id: str,
        txp_id: str,
        engine: str,
        scenario_type: str,
        condition: str,
        expected_det: bool,
        severity: str,
        explanation: str,
    ) -> None:
        nonlocal gt_idx
        gt_rows.append(
            {
                "test_case_id": f"TC{gt_idx:04d}",
                "transaction_id": txn_id,
                "transaction_product_id": txp_id,
                "expected_engine": engine,
                "scenario_type": scenario_type,
                "injected_condition": condition,
                "expected_detection": expected_det,
                "expected_severity": severity,
                "explanation": explanation,
            }
        )
        gt_idx += 1

    # ------------------------------------------------------------------
    # Step 1: Generate baseline transaction_products + advisor/store/fairness patterns
    # ------------------------------------------------------------------
    for _, txn_series in transactions_df.iterrows():
        txn = txn_series.to_dict()
        tid = txn["transaction_id"]
        sid = txn["store_id"]
        adv = txn["advisor_id"]
        tdate = txn["transaction_date"]
        ttime = txn["transaction_time"]
        cinfo = cust_map[txn["customer_id"]]
        cseg = cinfo["customer_segment"]
        is_post_shift = tdate >= "2026-07-01"

        # Choose 2 to 4 products evaluated per transaction (avg ~2.7 -> ~13,500 rows)
        # Prioritize GAP Insurance & Extended Warranty inclusion (~62%) for rich monthly rates
        chosen_types: list[str] = []
        if py_rng.random() < 0.62:
            chosen_types.append("Extended Warranty")
        if py_rng.random() < 0.62:
            chosen_types.append("GAP Insurance")
        other_types = [p for p in PRODUCT_CATEGORIES if p not in chosen_types]
        n_more = py_rng.choices([1, 2, 3], weights=[0.58, 0.33, 0.09], k=1)[0]
        n_more = min(n_more, len(other_types))
        chosen_types.extend(py_rng.sample(other_types, k=n_more))
        if len(chosen_types) < 2:
            remaining = [p for p in PRODUCT_CATEGORIES if p not in chosen_types]
            chosen_types.append(py_rng.choice(remaining))

        for ptype in chosen_types:
            txp_id = f"TXP{txp_idx:06d}"
            txp_idx += 1

            p_info = py_rng.choice(catalog_by_type[ptype])
            pol = get_applicable_policy(policy_lookup, sid, ptype, tdate)
            elig_status, elig_reason = evaluate_eligibility(txn, ptype)

            base_price, base_cost, cov_term = compute_normal_product_price(p_info, txn, pol, py_rng)

            # Apply systematic Advisor-Level & Store-Level & Fairness patterns cleanly
            fairness_tag: str | None = None
            advisor_tag: str | None = None

            # --- Advisor behavioral patterns (Section 6C) ---
            offer_prob = 0.88 if elig_status == "Eligible" else 0.0
            purchase_prob = 0.48
            price_mult = 1.00
            extra_exc_prob = 0.025

            # ADV003 (STORE001): Unusually high GAP offer rate (even borderline/pushy)
            if adv == "ADV003" and ptype == "GAP Insurance":
                if elig_status == "Eligible":
                    offer_prob = 0.98
                    advisor_tag = "high_gap_offer_rate"

            # ADV019 (STORE004): Unusually low GAP offer rate
            if adv == "ADV019" and ptype == "GAP Insurance" and elig_status == "Eligible":
                offer_prob = 0.28
                advisor_tag = "low_gap_offer_rate"

            # ADV012 (STORE003): Unusually high product purchase/conversion rate
            if adv == "ADV012" and elig_status == "Eligible":
                offer_prob = 0.94
                purchase_prob = 0.82
                advisor_tag = "high_product_purchase_rate"

            # ADV007 (STORE002): Consistently elevated average product pricing
            if adv == "ADV007" and ptype in ("Extended Warranty", "Vehicle Protection Package"):
                price_mult *= 1.19
                advisor_tag = "unusual_advisor_pricing"

            # ADV014 (STORE003): Sudden change in behavior starting 2026-07-01
            if adv == "ADV014" and is_post_shift and elig_status == "Eligible":
                offer_prob = 0.97
                purchase_prob = 0.68
                price_mult *= 1.21
                extra_exc_prob = 0.22
                advisor_tag = "sudden_advisor_behavior_change"

            # ADV022 (STORE005): Unusually high exception request rate
            if adv == "ADV022" and elig_status == "Eligible":
                extra_exc_prob = 0.28
                advisor_tag = "high_exception_request_rate"

            # STORE005: Store-level elevated pricing on Vehicle Protection Package & Tire/Wheel
            if sid == "STORE005" and ptype in ("Vehicle Protection Package", "Tire and Wheel Protection"):
                price_mult *= 1.12
                if advisor_tag is None:
                    advisor_tag = "unusual_store_difference"

            # STORE004: Sudden store-level price surge on Tire and Wheel Protection in 2026-08+
            if sid == "STORE004" and ptype == "Tire and Wheel Protection" and tdate >= "2026-08-01":
                price_mult *= 1.22
                advisor_tag = "sudden_store_price_change"

            # --- Fairness patterns (Section 6D) ---
            # 1. ADV008 (STORE002): Unexplained lower Extended Warranty offer rate for Value-Focused vs Premium Enthusiast
            if (
                adv == "ADV008"
                and ptype == "Extended Warranty"
                and elig_status == "Eligible"
                and txn["financing_type"] == "Loan"
            ):
                if cseg == "Value-Focused":
                    offer_prob = 0.40
                    fairness_tag = "unexplained_offer_rate_disparity"
                elif cseg == "Premium Enthusiast":
                    offer_prob = 0.94
                    fairness_tag = "unexplained_offer_rate_disparity"

            # 2. ADV004 (STORE001): Unexplained purchase outcome difference across comparable Loan customers
            if (
                adv == "ADV004"
                and elig_status == "Eligible"
                and txn["financing_type"] == "Loan"
                and ptype in ("Extended Warranty", "GAP Insurance")
            ):
                if cseg == "Value-Focused":
                    purchase_prob = 0.22
                    fairness_tag = "unexplained_purchase_outcome_disparity"
                elif cseg == "Standard Retail":
                    purchase_prob = 0.72
                    fairness_tag = "unexplained_purchase_outcome_disparity"

            # 3. ADV013 (STORE003): Unexplained higher price for Value-Focused / Commuter vs Commercial Fleet / Premium
            if (
                adv == "ADV013"
                and ptype == "Extended Warranty"
                and p_info["coverage_level"] == "Standard"
                and elig_status == "Eligible"
            ):
                if cseg in ("Value-Focused", "Commuter"):
                    price_mult *= 1.18
                    fairness_tag = "unexplained_pricing_disparity"
                elif cseg in ("Commercial Fleet", "Premium Enthusiast"):
                    price_mult *= 0.92
                    fairness_tag = "unexplained_pricing_disparity"

            # 4. Intra-store advisor disparity at STORE001 on GAP Insurance (ADV002 vs ADV005)
            if sid == "STORE001" and ptype == "GAP Insurance" and elig_status == "Eligible":
                if adv == "ADV002":
                    price_mult *= 1.16
                    fairness_tag = "intra_store_advisor_disparity"
                elif adv == "ADV005":
                    price_mult *= 0.90
                    fairness_tag = "intra_store_advisor_disparity"

            # Small sample safeguard group: STORE005 + EV/Hybrid + Lease
            if sid == "STORE005" and txn["vehicle_category"] == "EV/Hybrid" and txn["financing_type"] == "Lease":
                fairness_tag = "small_sample_group_withhold"
            elif sid in ("STORE001", "STORE005") and ptype == "Tire and Wheel Protection" and p_info["coverage_level"] == "Standard" and elig_status == "Eligible":
                if fairness_tag is None:
                    fairness_tag = "inter_store_disparity"

            # Apply price multiplier & keep within policy ceiling unless an exception occurs
            final_price = round(base_price * price_mult, 2)
            max_p = float(pol["maximum_price"])
            min_p = float(pol["minimum_price"])
            thr_p = float(pol["approval_threshold"])

            # Cancelled vehicle transactions -> products not finalized
            if txn["transaction_status"] == "Cancelled":
                offered = False
                purchased = False
                declined = False
                not_offered = True
                p_status = "Not Offered"
                offer_dt = None
                p_price = np.nan
                appr_price = np.nan
                elig_reason_out = "Vehicle transaction cancelled prior to F&I completion"
            elif elig_status == "Ineligible":
                offered = False
                purchased = False
                declined = False
                not_offered = True
                p_status = "Not Offered"
                offer_dt = None
                p_price = np.nan
                appr_price = np.nan
                elig_reason_out = elig_reason
            else:
                if py_rng.random() < offer_prob:
                    offered = True
                    offer_dt = tdate
                    # Slight purchase propensity adjustment by segment/coverage (organic)
                    seg_adj = 0.05 if cseg == "Premium Enthusiast" else (-0.04 if cseg == "Value-Focused" else 0.0)
                    eff_purch_prob = min(0.92, max(0.10, purchase_prob + seg_adj))
                    purchased = py_rng.random() < eff_purch_prob
                    declined = not purchased
                    not_offered = False
                    p_status = "Purchased" if purchased else "Declined"
                    elig_reason_out = elig_reason

                    # Cap normal pricing unless an exception is generated
                    is_normal_exc = py_rng.random() < extra_exc_prob
                    if is_normal_exc and pol["approval_required"]:
                        # Normal approved exception (either high-tier markup or VIP discount)
                        if py_rng.random() < 0.65:
                            final_price = round(py_rng.uniform(thr_p * 1.01, max_p * 0.99), 2)
                            exc_type = "Price Above Threshold"
                        else:
                            final_price = round(py_rng.uniform(min_p * 0.88, min_p * 0.98), 2)
                            exc_type = "Price Below Minimum"
                        appr_price = final_price
                        req_dt = datetime.fromisoformat(f"{tdate}T{ttime}")
                        app_dt = req_dt + timedelta(minutes=py_rng.randint(8, 45))
                        exception_rows.append(
                            {
                                "exception_id": next_exc_id(),
                                "transaction_product_id": txp_id,
                                "exception_type": exc_type,
                                "requested_price": final_price,
                                "approved_price": appr_price,
                                "requested_by": adv,
                                "approved_by": store_managers[sid],
                                "approval_status": "Approved",
                                "request_timestamp": req_dt.isoformat(),
                                "approval_timestamp": app_dt.isoformat(),
                                "rejection_reason": None,
                                "exception_comments": "Standard manager-approved F&I pricing exception",
                            }
                        )
                    else:
                        if not pol["approval_required"]:
                            final_price = round(min(final_price, max_p * 0.98), 2)
                        else:
                            final_price = round(min(final_price, thr_p * 0.99), 2)
                        appr_price = final_price

                    p_price = final_price
                else:
                    offered = False
                    purchased = False
                    declined = False
                    not_offered = True
                    p_status = "Not Offered"
                    offer_dt = None
                    p_price = np.nan
                    appr_price = np.nan
                    elig_reason_out = "Documented customer waiver of F&I product presentation"

            # Valid product cancellation for ~4% of normally purchased products
            cancel_status = "Not Cancelled"
            cancel_date = None
            refund_amt = 0.00
            if purchased and txn["transaction_status"] == "Completed" and py_rng.random() < 0.042:
                days_after = py_rng.randint(5, 45)
                c_dt = date.fromisoformat(tdate) + timedelta(days=days_after)
                if c_dt <= date(2026, 12, 1):
                    p_status = "Cancelled"
                    cancel_status = "Cancelled"
                    cancel_date = c_dt.isoformat()
                    if days_after <= 30:
                        refund_amt = round(float(p_price), 2)
                    else:
                        term_days = max(365, cov_term * 30)
                        prorate = max(0.20, (term_days - days_after) / term_days)
                        refund_amt = round(max(50.00, float(p_price) * prorate - 50.00), 2)

            tp_row = {
                "transaction_product_id": txp_id,
                "transaction_id": tid,
                "product_id": p_info["product_id"],
                "product_type": ptype,
                "product_category": p_info["product_category"],
                "product_offered": offered,
                "offer_date": offer_dt,
                "product_status": p_status,
                "product_purchased": purchased,
                "product_declined": declined,
                "product_not_offered": not_offered,
                "eligibility_status": elig_status,
                "eligibility_reason": elig_reason_out,
                "product_price": p_price,
                "approved_price": appr_price,
                "base_product_cost": base_cost,
                "coverage_level": p_info["coverage_level"],
                "coverage_term_months": cov_term,
                "product_provider": p_info["provider"],
                "cancellation_status": cancel_status,
                "cancellation_date": cancel_date,
                "refund_amount": refund_amt,
            }
            tp_rows.append(tp_row)
            tp_meta.append(
                {
                    "txp_idx": len(tp_rows) - 1,
                    "txn": txn,
                    "policy": pol,
                    "fairness_tag": fairness_tag,
                    "advisor_tag": advisor_tag,
                    "injected": False,
                }
            )

            # Generate valid baseline consent_disclosures for every offered product
            if offered:
                base_dt = datetime.fromisoformat(f"{tdate}T{ttime}")
                disc_dt = base_dt + timedelta(minutes=py_rng.randint(2, 12))
                cons_dt = disc_dt + timedelta(minutes=py_rng.randint(3, 15))
                disc_req = bool(pol["disclosure_required"])

                if disc_req:
                    d_status = "Provided"
                    d_ts = disc_dt.isoformat()
                    d_method = py_rng.choice(["Digital Portal", "Paper Packet", "In-Person Review"])
                else:
                    # Policy does NOT require disclosure (e.g., v1 Maintenance Plan)
                    d_status = "Not Required"
                    d_ts = None
                    d_method = "None"

                c_status = "Obtained" if purchased else "Declined"
                c_method = py_rng.choice(["E-Signature", "Wet Signature"]) if purchased else py_rng.choice(["E-Signature", "Verbal Recorded"])
                sig_status = "Verified" if c_method == "E-Signature" else "Not Applicable"
                cust_dec = "Cancelled" if cancel_status == "Cancelled" else ("Accepted" if purchased else "Declined")

                consent_rows.append(
                    {
                        "consent_record_id": next_cns_id(),
                        "transaction_product_id": txp_id,
                        "consent_status": c_status,
                        "consent_timestamp": cons_dt.isoformat(),
                        "consent_method": c_method,
                        "disclosure_status": d_status,
                        "disclosure_timestamp": d_ts,
                        "disclosure_method": d_method,
                        "customer_decision": cust_dec,
                        "document_reference": f"DOC-{tdate[:4]}-{txp_idx:06d}",
                        "digital_signature_status": sig_status,
                        "documentation_status": "Complete",
                    }
                )

    # Index helper lookups for targeted anomaly injection
    consent_by_txp = {r["transaction_product_id"]: i for i, r in enumerate(consent_rows)}
    exc_by_txp: dict[str, list[int]] = {}
    for i, r in enumerate(exception_rows):
        exc_by_txp.setdefault(r["transaction_product_id"], []).append(i)

    # ------------------------------------------------------------------
    # Step 2: Inject Controlled Anomalies & Evaluation Scenarios (Section 6)
    # ------------------------------------------------------------------
    # Select clean Completed, Purchased, Non-Cancelled, No-Prior-Exception candidates
    clean_purchased_indices = [
        m["txp_idx"]
        for m in tp_meta
        if tp_rows[m["txp_idx"]]["product_purchased"]
        and tp_rows[m["txp_idx"]]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed"
        and tp_rows[m["txp_idx"]]["transaction_product_id"] not in exc_by_txp
        and m["fairness_tag"] is None
    ]
    py_rng.shuffle(clean_purchased_indices)
    cursor = 0

    def take_candidates(count: int, pred=None) -> list[int]:
        nonlocal cursor
        selected: list[int] = []
        skipped: list[int] = []
        while cursor < len(clean_purchased_indices) and len(selected) < count:
            idx = clean_purchased_indices[cursor]
            cursor += 1
            if tp_meta[idx]["injected"]:
                continue
            if pred is None or pred(idx):
                tp_meta[idx]["injected"] = True
                selected.append(idx)
            else:
                skipped.append(idx)
        # Put skipped back after cursor? Simpler: iterate from start for filtered subsets
        return selected

    def take_filtered(count: int, pred) -> list[int]:
        selected: list[int] = []
        for m in tp_meta:
            idx = m["txp_idx"]
            if m["injected"]:
                continue
            if pred(idx, m):
                m["injected"] = True
                selected.append(idx)
                if len(selected) >= count:
                    break
        return selected

    # --- 6A. Pricing Anomalies ---
    # 1. Exceeds applicable maximum price (30 cases)
    for idx in take_filtered(
        30,
        lambda i, m: tp_rows[i]["product_purchased"]
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed"
        and tp_rows[i]["transaction_product_id"] not in exc_by_txp,
    ):
        row = tp_rows[idx]
        pol = tp_meta[idx]["policy"]
        txn = tp_meta[idx]["txn"]
        over_price = round(float(pol["maximum_price"]) * py_rng.uniform(1.16, 1.38), 2)
        row["product_price"] = over_price
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "Rule-Based Compliance",
            "Pricing Anomaly",
            "price_exceeds_maximum",
            True,
            "High",
            f"Product price ${over_price:.2f} exceeds policy {pol['policy_id']} maximum_price ${float(pol['maximum_price']):.2f}.",
        )

    # 2. Significantly higher than comparable transactions while under max cap (35 cases)
    for idx in take_filtered(
        35,
        lambda i, m: tp_rows[i]["product_purchased"]
        and tp_rows[i]["coverage_level"] in ("Basic", "Standard")
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed"
        and tp_rows[i]["transaction_product_id"] not in exc_by_txp,
    ):
        row = tp_rows[idx]
        pol = tp_meta[idx]["policy"]
        txn = tp_meta[idx]["txn"]
        # Push near upper policy limit for a Basic/Standard tier so peer z-score spikes without tripping hard max
        high_peer_price = round(float(pol["maximum_price"]) * py_rng.uniform(0.95, 0.99), 2)
        row["product_price"] = high_peer_price
        row["approved_price"] = high_peer_price
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "ML Anomaly Detection",
            "Pricing Anomaly",
            "price_outlier_vs_comparable",
            True,
            "Medium",
            f"Product price ${high_peer_price:.2f} for {row['coverage_level']} tier is a statistical outlier vs comparable transactions.",
        )

    # 3. Below permitted minimum (25 cases)
    for idx in take_filtered(
        25,
        lambda i, m: tp_rows[i]["product_purchased"]
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed"
        and tp_rows[i]["transaction_product_id"] not in exc_by_txp,
    ):
        row = tp_rows[idx]
        pol = tp_meta[idx]["policy"]
        txn = tp_meta[idx]["txn"]
        under_price = round(float(pol["minimum_price"]) * py_rng.uniform(0.62, 0.82), 2)
        row["product_price"] = under_price
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "Rule-Based Compliance",
            "Pricing Anomaly",
            "price_below_minimum",
            True,
            "Medium",
            f"Product price ${under_price:.2f} is below policy {pol['policy_id']} minimum_price ${float(pol['minimum_price']):.2f} without approved discount exception.",
        )

    # 4. Product price differs from approved price (25 cases)
    for idx in take_filtered(
        25,
        lambda i, m: tp_rows[i]["product_purchased"]
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed"
        and tp_rows[i]["transaction_product_id"] not in exc_by_txp,
    ):
        row = tp_rows[idx]
        pol = tp_meta[idx]["policy"]
        txn = tp_meta[idx]["txn"]
        approved_val = round(float(pol["approval_threshold"]) * 0.95, 2)
        charged_val = round(approved_val + py_rng.uniform(220.0, 420.0), 2)
        row["approved_price"] = approved_val
        row["product_price"] = charged_val
        req_dt = datetime.fromisoformat(f"{txn['transaction_date']}T{txn['transaction_time']}")
        app_dt = req_dt + timedelta(minutes=18)
        exception_rows.append(
            {
                "exception_id": next_exc_id(),
                "transaction_product_id": row["transaction_product_id"],
                "exception_type": "Price Above Threshold",
                "requested_price": approved_val,
                "approved_price": approved_val,
                "requested_by": txn["advisor_id"],
                "approved_by": store_managers[txn["store_id"]],
                "approval_status": "Approved",
                "request_timestamp": req_dt.isoformat(),
                "approval_timestamp": app_dt.isoformat(),
                "rejection_reason": None,
                "exception_comments": "Approved price mismatched against final billed product_price",
            }
        )
        exc_by_txp.setdefault(row["transaction_product_id"], []).append(len(exception_rows) - 1)
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "Rule-Based Compliance",
            "Pricing Anomaly",
            "price_differs_from_approved",
            True,
            "High",
            f"Charged product_price ${charged_val:.2f} differs from manager approved_price ${approved_val:.2f}.",
        )

    # 5. Missing approved-price information (25 cases)
    for idx in take_filtered(
        25,
        lambda i, m: tp_rows[i]["product_purchased"]
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed"
        and tp_rows[i]["transaction_product_id"] not in exc_by_txp,
    ):
        row = tp_rows[idx]
        txn = tp_meta[idx]["txn"]
        row["approved_price"] = np.nan
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "Rule-Based Compliance",
            "Pricing Anomaly",
            "missing_approved_price",
            True,
            "Medium",
            "Purchased product record is missing required approved_price reference.",
        )

    # --- 6B. Compliance Scenarios ---
    # 6. Product purchased without recorded consent (30 cases)
    for idx in take_filtered(
        30,
        lambda i, m: tp_rows[i]["product_purchased"]
        and m["policy"]["consent_required"]
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed",
    ):
        row = tp_rows[idx]
        txn = tp_meta[idx]["txn"]
        c_idx = consent_by_txp[row["transaction_product_id"]]
        consent_rows[c_idx]["consent_status"] = "Missing"
        consent_rows[c_idx]["consent_timestamp"] = None
        consent_rows[c_idx]["consent_method"] = "None"
        consent_rows[c_idx]["digital_signature_status"] = "Unsigned"
        consent_rows[c_idx]["documentation_status"] = "Missing"
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "Rule-Based Compliance",
            "Compliance Violation",
            "missing_consent",
            True,
            "Critical",
            "Product purchased where policy requires consent, but consent_status is Missing.",
        )

    # 7. Required disclosure is missing (30 cases)
    for idx in take_filtered(
        30,
        lambda i, m: tp_rows[i]["product_purchased"]
        and m["policy"]["disclosure_required"]
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed",
    ):
        row = tp_rows[idx]
        txn = tp_meta[idx]["txn"]
        c_idx = consent_by_txp[row["transaction_product_id"]]
        consent_rows[c_idx]["disclosure_status"] = "Missing"
        consent_rows[c_idx]["disclosure_timestamp"] = None
        consent_rows[c_idx]["disclosure_method"] = "None"
        consent_rows[c_idx]["documentation_status"] = "Incomplete"
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "Rule-Based Compliance",
            "Compliance Violation",
            "missing_required_disclosure",
            True,
            "High",
            "Policy requires disclosure, but disclosure_status is Missing on purchased product.",
        )

    # 7b. Control negative test: disclosure not recorded when policy disclosure_required == False (20 cases)
    for idx in take_filtered(
        20,
        lambda i, m: tp_rows[i]["product_purchased"]
        and (not m["policy"]["disclosure_required"])
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed",
    ):
        row = tp_rows[idx]
        txn = tp_meta[idx]["txn"]
        pol = tp_meta[idx]["policy"]
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "Rule-Based Compliance",
            "Compliance Control Case",
            "disclosure_not_required_by_policy",
            False,
            "None",
            f"Disclosure timestamp is null, but {pol['policy_id']} ({pol['policy_version']}) sets disclosure_required=False; must not be flagged.",
        )

    # 8. Required documentation is incomplete (25 cases)
    for idx in take_filtered(
        25,
        lambda i, m: tp_rows[i]["product_purchased"]
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed",
    ):
        row = tp_rows[idx]
        txn = tp_meta[idx]["txn"]
        c_idx = consent_by_txp[row["transaction_product_id"]]
        consent_rows[c_idx]["document_reference"] = None
        consent_rows[c_idx]["digital_signature_status"] = "Invalid"
        consent_rows[c_idx]["documentation_status"] = "Incomplete"
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "Rule-Based Compliance",
            "Compliance Violation",
            "incomplete_documentation",
            True,
            "High",
            "Required document_reference is missing and digital_signature_status is Invalid.",
        )

    # 9. Product sold despite ineligibility (25 cases)
    for idx in take_filtered(
        25,
        lambda i, m: tp_rows[i]["eligibility_status"] == "Ineligible"
        and tp_rows[i]["product_not_offered"]
        and m["txn"]["transaction_status"] == "Completed",
    ):
        row = tp_rows[idx]
        txn = tp_meta[idx]["txn"]
        pol = tp_meta[idx]["policy"]
        p_info = next(p for p in PRODUCT_CATALOG if p["product_id"] == row["product_id"])
        price, base_cost, cov_term = compute_normal_product_price(p_info, txn, pol, py_rng)
        row["product_offered"] = True
        row["offer_date"] = txn["transaction_date"]
        row["product_status"] = "Purchased"
        row["product_purchased"] = True
        row["product_declined"] = False
        row["product_not_offered"] = False
        row["product_price"] = price
        row["approved_price"] = price
        row["base_product_cost"] = base_cost
        row["coverage_term_months"] = cov_term

        base_dt = datetime.fromisoformat(f"{txn['transaction_date']}T{txn['transaction_time']}")
        disc_dt = base_dt + timedelta(minutes=4)
        cons_dt = disc_dt + timedelta(minutes=5)
        consent_rows.append(
            {
                "consent_record_id": next_cns_id(),
                "transaction_product_id": row["transaction_product_id"],
                "consent_status": "Obtained",
                "consent_timestamp": cons_dt.isoformat(),
                "consent_method": "E-Signature",
                "disclosure_status": "Provided" if pol["disclosure_required"] else "Not Required",
                "disclosure_timestamp": disc_dt.isoformat() if pol["disclosure_required"] else None,
                "disclosure_method": "Digital Portal" if pol["disclosure_required"] else "None",
                "customer_decision": "Accepted",
                "document_reference": f"DOC-{txn['transaction_date'][:4]}-ELG{idx:05d}",
                "digital_signature_status": "Verified",
                "documentation_status": "Complete",
            }
        )
        consent_by_txp[row["transaction_product_id"]] = len(consent_rows) - 1
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "Rule-Based Compliance",
            "Compliance Violation",
            "sold_despite_ineligibility",
            True,
            "Critical",
            f"Product sold ({row['product_type']}) despite eligibility_status='Ineligible' ({row['eligibility_reason']}).",
        )

    # 10. Required pricing exception approval is missing (25 cases)
    for idx in take_filtered(
        25,
        lambda i, m: tp_rows[i]["product_purchased"]
        and m["policy"]["approval_required"]
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed"
        and tp_rows[i]["transaction_product_id"] not in exc_by_txp,
    ):
        row = tp_rows[idx]
        txn = tp_meta[idx]["txn"]
        pol = tp_meta[idx]["policy"]
        high_price = round(py_rng.uniform(float(pol["approval_threshold"]) * 1.03, float(pol["maximum_price"]) * 0.99), 2)
        row["product_price"] = high_price
        row["approved_price"] = np.nan
        # Create either a Missing approval row (half) or no exception row at all (half)
        if py_rng.random() < 0.5:
            req_dt = datetime.fromisoformat(f"{txn['transaction_date']}T{txn['transaction_time']}")
            exception_rows.append(
                {
                    "exception_id": next_exc_id(),
                    "transaction_product_id": row["transaction_product_id"],
                    "exception_type": "Price Above Threshold",
                    "requested_price": high_price,
                    "approved_price": np.nan,
                    "requested_by": txn["advisor_id"],
                    "approved_by": None,
                    "approval_status": "Missing",
                    "request_timestamp": req_dt.isoformat(),
                    "approval_timestamp": None,
                    "rejection_reason": None,
                    "exception_comments": "Price exceeds approval threshold; manager sign-off missing",
                }
            )
            exc_by_txp.setdefault(row["transaction_product_id"], []).append(len(exception_rows) - 1)
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "Rule-Based Compliance",
            "Compliance Violation",
            "missing_exception_approval",
            True,
            "High",
            f"Price ${high_price:.2f} exceeds approval_threshold ${float(pol['approval_threshold']):.2f} under policy {pol['policy_id']} without an Approved exception.",
        )

    # 11. Exception approval is rejected but transaction proceeds (22 cases)
    for idx in take_filtered(
        22,
        lambda i, m: tp_rows[i]["product_purchased"]
        and m["policy"]["approval_required"]
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed"
        and tp_rows[i]["transaction_product_id"] not in exc_by_txp,
    ):
        row = tp_rows[idx]
        txn = tp_meta[idx]["txn"]
        pol = tp_meta[idx]["policy"]
        req_price = round(float(pol["maximum_price"]) * 1.06, 2)
        row["product_price"] = req_price
        row["approved_price"] = np.nan
        req_dt = datetime.fromisoformat(f"{txn['transaction_date']}T{txn['transaction_time']}")
        app_dt = req_dt + timedelta(minutes=14)
        exception_rows.append(
            {
                "exception_id": next_exc_id(),
                "transaction_product_id": row["transaction_product_id"],
                "exception_type": "Price Above Threshold",
                "requested_price": req_price,
                "approved_price": np.nan,
                "requested_by": txn["advisor_id"],
                "approved_by": store_managers[txn["store_id"]],
                "approval_status": "Rejected",
                "request_timestamp": req_dt.isoformat(),
                "approval_timestamp": app_dt.isoformat(),
                "rejection_reason": "Requested markup exceeds maximum policy ceiling",
                "exception_comments": "Exception rejected by F&I Director, but product remained Purchased",
            }
        )
        exc_by_txp.setdefault(row["transaction_product_id"], []).append(len(exception_rows) - 1)
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "Rule-Based Compliance",
            "Compliance Violation",
            "rejected_exception_proceeded",
            True,
            "Critical",
            "Pricing exception request was Rejected, yet the transaction proceeded as Purchased.",
        )

    # 12. Duplicate product record within same transaction (20 cases -> distinct PK, duplicate product_id)
    for idx in take_filtered(
        20,
        lambda i, m: tp_rows[i]["product_purchased"]
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed",
    ):
        orig = tp_rows[idx]
        txn = tp_meta[idx]["txn"]
        dup_txp_id = f"TXP{txp_idx:06d}"
        txp_idx += 1
        dup_row = dict(orig)
        dup_row["transaction_product_id"] = dup_txp_id
        tp_rows.append(dup_row)
        tp_meta.append(
            {
                "txp_idx": len(tp_rows) - 1,
                "txn": txn,
                "policy": tp_meta[idx]["policy"],
                "fairness_tag": None,
                "advisor_tag": None,
                "injected": True,
            }
        )
        orig_c = consent_rows[consent_by_txp[orig["transaction_product_id"]]]
        dup_c = dict(orig_c)
        dup_c["consent_record_id"] = next_cns_id()
        dup_c["transaction_product_id"] = dup_txp_id
        consent_rows.append(dup_c)
        consent_by_txp[dup_txp_id] = len(consent_rows) - 1
        add_gt(
            txn["transaction_id"],
            dup_txp_id,
            "Rule-Based Compliance",
            "Compliance Violation",
            "duplicate_product_record",
            True,
            "High",
            f"Duplicate active product {orig['product_id']} ({orig['product_type']}) recorded on transaction {txn['transaction_id']}.",
        )

    # 13. Invalid product cancellation documentation (22 cases)
    for idx in take_filtered(
        22,
        lambda i, m: tp_rows[i]["product_purchased"]
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed",
    ):
        row = tp_rows[idx]
        txn = tp_meta[idx]["txn"]
        c_dt = (date.fromisoformat(txn["transaction_date"]) + timedelta(days=12)).isoformat()
        row["product_status"] = "Cancelled"
        row["cancellation_status"] = "Invalid Cancellation"
        row["cancellation_date"] = c_dt
        row["refund_amount"] = 0.00  # Required refund omitted / documentation invalid
        c_idx = consent_by_txp[row["transaction_product_id"]]
        consent_rows[c_idx]["customer_decision"] = "Cancelled"
        consent_rows[c_idx]["documentation_status"] = "Incomplete"
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "Rule-Based Compliance",
            "Compliance Violation",
            "invalid_cancellation_documentation",
            True,
            "High",
            "Product cancelled within 30-day full-refund window with $0.00 refund and Incomplete cancellation documentation.",
        )

    # 14. Inconsistent timestamps: consent signed BEFORE disclosure was provided (25 cases)
    for idx in take_filtered(
        25,
        lambda i, m: tp_rows[i]["product_purchased"]
        and m["policy"]["disclosure_required"]
        and tp_rows[i]["cancellation_status"] == "Not Cancelled"
        and m["txn"]["transaction_status"] == "Completed",
    ):
        row = tp_rows[idx]
        txn = tp_meta[idx]["txn"]
        c_idx = consent_by_txp[row["transaction_product_id"]]
        base_dt = datetime.fromisoformat(f"{txn['transaction_date']}T{txn['transaction_time']}")
        consent_rows[c_idx]["consent_timestamp"] = (base_dt + timedelta(minutes=2)).isoformat()
        consent_rows[c_idx]["disclosure_timestamp"] = (base_dt + timedelta(minutes=95)).isoformat()
        consent_rows[c_idx]["documentation_status"] = "Inconsistent"
        add_gt(
            txn["transaction_id"],
            row["transaction_product_id"],
            "Rule-Based Compliance",
            "Compliance Violation",
            "inconsistent_timestamps",
            True,
            "Medium",
            "Customer consent_timestamp precedes required disclosure_timestamp by >90 minutes.",
        )

    # 15. Pending exception approvals on Pending deals awaiting manager review (15 cases)
    pending_exc_added = 0
    for m in tp_meta:
        if pending_exc_added >= 15:
            break
        idx = m["txp_idx"]
        row = tp_rows[idx]
        txn = m["txn"]
        pol = m["policy"]
        if (
            txn["transaction_status"] == "Pending"
            and row["product_offered"]
            and pol["approval_required"]
            and row["transaction_product_id"] not in exc_by_txp
        ):
            req_price = round(float(pol["approval_threshold"]) * 1.04, 2)
            row["product_price"] = req_price
            row["approved_price"] = np.nan
            req_dt = datetime.fromisoformat(f"{txn['transaction_date']}T{txn['transaction_time']}")
            exception_rows.append(
                {
                    "exception_id": next_exc_id(),
                    "transaction_product_id": row["transaction_product_id"],
                    "exception_type": "Price Above Threshold",
                    "requested_price": req_price,
                    "approved_price": np.nan,
                    "requested_by": txn["advisor_id"],
                    "approved_by": None,
                    "approval_status": "Pending",
                    "request_timestamp": req_dt.isoformat(),
                    "approval_timestamp": None,
                    "rejection_reason": None,
                    "exception_comments": "Awaiting F&I Director review on Pending transaction",
                }
            )
            exc_by_txp.setdefault(row["transaction_product_id"], []).append(len(exception_rows) - 1)
            pending_exc_added += 1

    # --- 6C & 6D: Log representative ground-truth entries for Advisor, Store & Fairness patterns ---
    advisor_sample_caps = {
        "high_gap_offer_rate": 25,
        "low_gap_offer_rate": 25,
        "high_product_purchase_rate": 25,
        "unusual_advisor_pricing": 25,
        "sudden_advisor_behavior_change": 25,
        "high_exception_request_rate": 25,
        "unusual_store_difference": 20,
        "sudden_store_price_change": 20,
    }
    advisor_counts = {k: 0 for k in advisor_sample_caps}
    for m in tp_meta:
        tag = m["advisor_tag"]
        if tag in advisor_counts and advisor_counts[tag] < advisor_sample_caps[tag]:
            idx = m["txp_idx"]
            row = tp_rows[idx]
            txn = m["txn"]
            advisor_counts[tag] += 1
            add_gt(
                txn["transaction_id"],
                row["transaction_product_id"],
                "ML Anomaly Detection",
                "Advisor/Store Anomaly",
                tag,
                True,
                "Medium",
                f"Part of systemic pattern '{tag}' for {txn['advisor_id']} at {txn['store_id']} ({txn['transaction_date'][:7]}).",
            )

    fairness_caps = {
        "unexplained_offer_rate_disparity": (True, "High", "Unexplained offer rate gap across comparable Loan customer segments for ADV008 at STORE002."),
        "unexplained_purchase_outcome_disparity": (True, "High", "Unexplained purchase outcome disparity across comparable Loan customer segments for ADV004 at STORE001."),
        "unexplained_pricing_disparity": (True, "High", "Unexplained pricing disparity for identical Standard Extended Warranty coverage across segments for ADV013 at STORE003."),
        "intra_store_advisor_disparity": (True, "Medium", "Systematic pricing difference between ADV002 and ADV005 within STORE001 for comparable GAP Insurance."),
        "inter_store_disparity": (True, "Medium", "Comparable Standard Tire and Wheel Protection priced systematically higher at STORE005 vs STORE001."),
        "small_sample_group_withhold": (False, "None", "Small comparison subgroup (STORE005 + EV/Hybrid + Lease, n < 15); fairness engine must withhold statistical conclusions."),
    }
    fairness_counts = {k: 0 for k in fairness_caps}
    for m in tp_meta:
        ftag = m["fairness_tag"]
        if ftag in fairness_counts and fairness_counts[ftag] < 25:
            idx = m["txp_idx"]
            row = tp_rows[idx]
            txn = m["txn"]
            det, sev, desc = fairness_caps[ftag]
            fairness_counts[ftag] += 1
            sc_type = "Fairness Small Sample Safeguard" if not det else "Fairness Disparity"
            add_gt(
                txn["transaction_id"],
                row["transaction_product_id"],
                "Fairness Analytics",
                sc_type,
                ftag,
                det,
                sev,
                desc,
            )

    # Legitimate Fairness Control Scenarios (expected_detection = False)
    # A. Legitimate price difference due to coverage_level (Premium vs Standard)
    legit_level_count = 0
    for m in tp_meta:
        if legit_level_count >= 20:
            break
        idx = m["txp_idx"]
        row = tp_rows[idx]
        if (
            not m["injected"]
            and m["fairness_tag"] is None
            and row["product_purchased"]
            and row["product_type"] == "Extended Warranty"
            and row["coverage_level"] == "Premium"
        ):
            legit_level_count += 1
            add_gt(
                m["txn"]["transaction_id"],
                row["transaction_product_id"],
                "Fairness Analytics",
                "Fairness Legitimate Difference",
                "legitimate_coverage_level_price_diff",
                False,
                "None",
                "Higher Extended Warranty price is legitimately explained by Premium coverage_level vs Standard/Basic.",
            )

    # B. Legitimate price difference due to contract duration (60/72m vs 36m)
    legit_term_count = 0
    for m in tp_meta:
        if legit_term_count >= 20:
            break
        idx = m["txp_idx"]
        row = tp_rows[idx]
        if (
            not m["injected"]
            and m["fairness_tag"] is None
            and row["product_purchased"]
            and row["coverage_level"] == "Standard"
            and row["coverage_term_months"] >= 60
        ):
            legit_term_count += 1
            add_gt(
                m["txn"]["transaction_id"],
                row["transaction_product_id"],
                "Fairness Analytics",
                "Fairness Legitimate Difference",
                "legitimate_coverage_duration_price_diff",
                False,
                "None",
                f"Higher price is legitimately explained by longer coverage_term_months ({row['coverage_term_months']} months).",
            )

    # C. Legitimate offer difference explained by eligibility_status == Ineligible
    legit_elig_count = 0
    for m in tp_meta:
        if legit_elig_count >= 20:
            break
        idx = m["txp_idx"]
        row = tp_rows[idx]
        if (
            not m["injected"]
            and row["eligibility_status"] == "Ineligible"
            and row["product_not_offered"]
            and row["product_type"] == "GAP Insurance"
        ):
            legit_elig_count += 1
            add_gt(
                m["txn"]["transaction_id"],
                row["transaction_product_id"],
                "Fairness Analytics",
                "Fairness Legitimate Difference",
                "legitimate_eligibility_difference",
                False,
                "None",
                f"GAP Insurance not offered due to documented ineligibility ({row['eligibility_reason']}); not an unfairness finding.",
            )

    tp_df = pd.DataFrame(tp_rows)
    consent_df = pd.DataFrame(consent_rows)
    exceptions_df = pd.DataFrame(exception_rows)
    gt_df = pd.DataFrame(gt_rows)

    # ------------------------------------------------------------------
    # Step 3: Derive advisor_monthly_performance.csv strictly from source tables
    # ------------------------------------------------------------------
    perf_df = compute_advisor_monthly_performance(transactions_df, tp_df, advisors_df)

    # ------------------------------------------------------------------
    # Step 4: Build Data Dictionary covering every file & column
    # ------------------------------------------------------------------
    dict_df = build_data_dictionary()

    return {
        "stores": stores_df,
        "advisors": advisors_df,
        "customers": customers_df,
        "dealership_policies": policies_df,
        "transactions": transactions_df,
        "transaction_products": tp_df,
        "consent_disclosures": consent_df,
        "exception_approvals": exceptions_df,
        "advisor_monthly_performance": perf_df,
        "test_ground_truth": gt_df,
        "data_dictionary": dict_df,
    }


def compute_advisor_monthly_performance(
    transactions_df: pd.DataFrame,
    tp_df: pd.DataFrame,
    advisors_df: pd.DataFrame,
) -> pd.DataFrame:
    """Calculate advisor_monthly_performance strictly from underlying transactions and transaction_products."""
    txns = transactions_df.copy()
    txns["performance_month"] = txns["transaction_date"].str.slice(0, 7)

    merged = tp_df.merge(
        txns[["transaction_id", "advisor_id", "store_id", "performance_month"]],
        on="transaction_id",
        how="left",
    )

    months = sorted(txns["performance_month"].unique().tolist())
    rows: list[dict[str, Any]] = []
    perf_idx = 1

    # Pre-index transaction-level eligible flag (>=1 eligible product on txn)
    elig_txns_set = set(
        merged.loc[merged["eligibility_status"] == "Eligible", "transaction_id"].unique()
    )

    txn_groups = txns.groupby(["advisor_id", "performance_month"])
    tp_groups = merged.groupby(["advisor_id", "performance_month"])

    for _, adv in advisors_df.iterrows():
        adv_id = adv["advisor_id"]
        sid = adv["store_id"]
        for month in months:
            if (adv_id, month) in txn_groups.groups:
                t_sub = txn_groups.get_group((adv_id, month))
                total_txns = int(len(t_sub))
                elig_txns = int(t_sub["transaction_id"].isin(elig_txns_set).sum())
            else:
                total_txns = 0
                elig_txns = 0

            if (adv_id, month) in tp_groups.groups:
                p_sub = tp_groups.get_group((adv_id, month))
                prod_offered = int(p_sub["product_offered"].sum())
                purch_sub = p_sub[p_sub["product_purchased"]]
                prod_purchased = int(len(purch_sub))
                total_rev = round(float(purch_sub["product_price"].fillna(0.0).sum()), 2)
                avg_price = round(total_rev / prod_purchased, 2) if prod_purchased > 0 else 0.00

                # GAP rates: denominator = GAP eligible rows in that month
                gap_elig = p_sub[
                    (p_sub["product_type"] == "GAP Insurance")
                    & (p_sub["eligibility_status"] == "Eligible")
                ]
                gap_denom = len(gap_elig)
                gap_offer_rate = round(100.0 * float(gap_elig["product_offered"].sum()) / gap_denom, 2) if gap_denom > 0 else 0.00
                gap_purch_rate = round(100.0 * float(gap_elig["product_purchased"].sum()) / gap_denom, 2) if gap_denom > 0 else 0.00

                # Warranty rates: denominator = Extended Warranty eligible rows in that month
                war_elig = p_sub[
                    (p_sub["product_type"] == "Extended Warranty")
                    & (p_sub["eligibility_status"] == "Eligible")
                ]
                war_denom = len(war_elig)
                war_offer_rate = round(100.0 * float(war_elig["product_offered"].sum()) / war_denom, 2) if war_denom > 0 else 0.00
                war_purch_rate = round(100.0 * float(war_elig["product_purchased"].sum()) / war_denom, 2) if war_denom > 0 else 0.00
            else:
                prod_offered = 0
                prod_purchased = 0
                total_rev = 0.00
                avg_price = 0.00
                gap_offer_rate = 0.00
                gap_purch_rate = 0.00
                war_offer_rate = 0.00
                war_purch_rate = 0.00

            rows.append(
                {
                    "performance_id": f"PERF{perf_idx:05d}",
                    "advisor_id": adv_id,
                    "store_id": sid,
                    "performance_month": month,
                    "total_transactions": total_txns,
                    "eligible_transactions": elig_txns,
                    "products_offered": prod_offered,
                    "products_purchased": prod_purchased,
                    "total_product_revenue": total_rev,
                    "average_product_price": avg_price,
                    "gap_offer_rate": gap_offer_rate,
                    "gap_purchase_rate": gap_purch_rate,
                    "warranty_offer_rate": war_offer_rate,
                    "warranty_purchase_rate": war_purch_rate,
                }
            )
            perf_idx += 1

    return pd.DataFrame(rows)


def build_data_dictionary() -> pd.DataFrame:
    """Document every column across all generated CSV files."""
    specs: list[tuple[str, str, str, str, str, str, bool, str, str]] = [
        # transactions.csv
        ("transactions.csv", "transaction_id", "String", "Unique identifier for a vehicle purchase transaction", "TXN000001", "TXN######", False, "Primary Key", "Links vehicle sale to F&I products and audit results"),
        ("transactions.csv", "customer_id", "String", "Foreign key referencing fictional customer profile", "CUST000123", "CUST######", False, "customers.csv", "Supports customer history and segment stratification"),
        ("transactions.csv", "transaction_date", "Date (YYYY-MM-DD)", "Date vehicle purchase occurred", "2026-03-14", "2025-10-01 to 2026-11-30", False, "dealership_policies.csv", "Determines effective policy version and time trends"),
        ("transactions.csv", "transaction_time", "Time (HH:MM:SS)", "Local dealership timestamp of transaction", "14:22:09", "09:00:00 to 19:59:59", False, "None", "Orders consent/disclosure/exception events"),
        ("transactions.csv", "store_id", "String", "Foreign key referencing dealership store", "STORE001", "STORE001-STORE005", False, "stores.csv", "Enables store-level benchmarking and policy lookup"),
        ("transactions.csv", "advisor_id", "String", "Foreign key referencing F&I advisor assigned to deal", "ADV003", "ADV001-ADV025", False, "advisors.csv", "Enables advisor-level compliance, ML, and fairness audits"),
        ("transactions.csv", "vehicle_id", "String", "Unique synthetic vehicle identifier for the deal", "VEH000001", "VEH######", False, "None", "Identifies the purchased vehicle"),
        ("transactions.csv", "vehicle_make", "String", "Vehicle manufacturer name", "Toyota", "Toyota, Honda, Ford, Chevrolet, BMW, etc.", False, "None", "Provides vehicle context for pricing analysis"),
        ("transactions.csv", "vehicle_model", "String", "Vehicle model name", "RAV4", "Catalog models", False, "None", "Provides vehicle context for pricing analysis"),
        ("transactions.csv", "vehicle_year", "Integer", "Model year of the purchased vehicle", "2025", "2015-2026", False, "None", "Used in warranty, tire, and maintenance eligibility rules"),
        ("transactions.csv", "vehicle_category", "String", "Standardized vehicle body/powertrain segment", "SUV", "Sedan, SUV, Truck, Luxury, EV/Hybrid", False, "None", "Stratification control variable for fairness & ML engines"),
        ("transactions.csv", "vehicle_condition", "String", "Sale condition classification", "New", "New, Certified Pre-Owned, Used", False, "None", "Controls eligibility and baseline pricing expectations"),
        ("transactions.csv", "vehicle_price", "Decimal (2 dp)", "Negotiated vehicle purchase price in USD", "35420.00", "> 0.00", False, "None", "Used to compute LTV ratio and deal size"),
        ("transactions.csv", "down_payment", "Decimal (2 dp)", "Upfront cash/trade-in equity paid by buyer in USD", "5000.00", ">= 0.00", False, "None", "Determines financed principal and GAP eligibility"),
        ("transactions.csv", "financing_type", "String", "Payment structure for the vehicle purchase", "Loan", "Loan, Lease, Cash", False, "None", "Primary driver of GAP eligibility and fairness comparison"),
        ("transactions.csv", "loan_amount", "Decimal (2 dp)", "Financed principal amount (0.00 for Cash)", "30420.00", ">= 0.00", False, "None", "Computes LTV ratio for GAP policy validation"),
        ("transactions.csv", "loan_term_months", "Integer", "Duration of loan or lease in months (0 for Cash)", "60", "0, 24, 36, 48, 60, 72, 84", False, "None", "Like-for-like fairness control for financing terms"),
        ("transactions.csv", "interest_rate", "Decimal (2 dp)", "Annual percentage rate (0.00 for Cash)", "5.85", "0.00-15.00", False, "None", "Captures financing cost context"),
        ("transactions.csv", "transaction_status", "String", "Final operational state of the vehicle deal", "Completed", "Completed, Pending, Cancelled", False, "None", "Guards against flagging pre-F&I cancelled deals"),
        ("transactions.csv", "state", "String", "US state abbreviation of the dealership store", "CA", "CA, WA, IL, OH, TX", False, "stores.csv", "Geographic grouping"),
        ("transactions.csv", "region", "String", "Dealership geographic region", "West", "West, Midwest, South", False, "stores.csv", "Regional fairness and operational comparison"),
        ("transactions.csv", "currency", "String", "ISO currency code for all monetary values", "USD", "USD", False, "None", "Explicitly standardizes monetary units"),

        # transaction_products.csv
        ("transaction_products.csv", "transaction_product_id", "String", "Unique primary key for each transaction-product evaluation", "TXP000001", "TXP######", False, "Primary Key", "Links product records to consent, exceptions, and ground truth"),
        ("transaction_products.csv", "transaction_id", "String", "Foreign key referencing vehicle transaction", "TXN000001", "TXN######", False, "transactions.csv", "Associates F&I product evaluation with vehicle deal"),
        ("transaction_products.csv", "product_id", "String", "Catalog identifier for specific F&I product tier", "PROD002", "PROD001-PROD012", False, "None", "Identifies exact product configuration"),
        ("transaction_products.csv", "product_type", "String", "Canonical F&I product type matching policy table", "Extended Warranty", "5 canonical product types", False, "dealership_policies.csv", "Joins each product evaluation to governing policy"),
        ("transaction_products.csv", "product_category", "String", "High-level F&I product category", "Extended Warranty", "5 canonical product categories", False, "None", "Supports category-level rollups and reporting"),
        ("transaction_products.csv", "product_offered", "Boolean", "Indicates whether the product was presented to the customer", "True", "True, False", False, "None", "Computes offer rates and identifies non-offer patterns"),
        ("transaction_products.csv", "offer_date", "Date (YYYY-MM-DD)", "Date product was offered (null when Not Offered)", "2026-03-14", "YYYY-MM-DD", True, "None", "Verifies chronological consistency with transaction_date"),
        ("transaction_products.csv", "product_status", "String", "Outcome status of the product evaluation", "Purchased", "Purchased, Declined, Not Offered, Cancelled", False, "None", "Summarizes lifecycle state consistently"),
        ("transaction_products.csv", "product_purchased", "Boolean", "True if customer purchased the product (including later cancelled)", "True", "True, False", False, "None", "Drives conversion metrics and revenue calculations"),
        ("transaction_products.csv", "product_declined", "Boolean", "True if offered and customer declined", "False", "True, False", False, "None", "Tracks customer decline decisions"),
        ("transaction_products.csv", "product_not_offered", "Boolean", "True if product was not offered to customer", "False", "True, False", False, "None", "Mutually exclusive with purchased/declined"),
        ("transaction_products.csv", "eligibility_status", "String", "Policy eligibility determination from vehicle/financing rules", "Eligible", "Eligible, Ineligible", False, "dealership_policies.csv", "Prevents false positives in fairness & detects ineligible sales"),
        ("transaction_products.csv", "eligibility_reason", "String", "Documented reason for eligibility or non-offer status", "Meets policy criteria", "Free-text standardized reasons", False, "None", "Provides explainability for compliance and fairness audits"),
        ("transaction_products.csv", "product_price", "Decimal (2 dp)", "Quoted or sold retail price in USD (null if Not Offered)", "2140.00", ">= 0.00", True, "None", "Primary input for pricing compliance and ML outlier detection"),
        ("transaction_products.csv", "approved_price", "Decimal (2 dp)", "Policy- or manager-approved price in USD (null if Not Offered or missing anomaly)", "2140.00", ">= 0.00", True, "exception_approvals.csv", "Detects overcharging vs approved amount or missing approvals"),
        ("transaction_products.csv", "base_product_cost", "Decimal (2 dp)", "Wholesale dealer cost of product in USD", "1155.60", "> 0.00", False, "None", "Enables margin analysis in ML anomaly engine"),
        ("transaction_products.csv", "coverage_level", "String", "Coverage tier evaluated for the product", "Standard", "Basic, Standard, Premium", False, "None", "Explains legitimate price differences in Fairness Engine"),
        ("transaction_products.csv", "coverage_term_months", "Integer", "Coverage contract length in months", "48", "12, 24, 36, 48, 60, 72", False, "None", "Explains legitimate duration-based price differences"),
        ("transaction_products.csv", "product_provider", "String", "Fictional third-party administrator or insurer name", "Aegis Auto Protection", "5 fictional providers", False, "None", "Supports provider-level breakdowns"),
        ("transaction_products.csv", "cancellation_status", "String", "Post-sale cancellation state", "Not Cancelled", "Not Cancelled, Cancelled, Invalid Cancellation", False, "None", "Identifies legitimate refunds vs invalid cancellation records"),
        ("transaction_products.csv", "cancellation_date", "Date (YYYY-MM-DD)", "Date product was cancelled (null if not cancelled)", "2026-04-02", "YYYY-MM-DD", True, "None", "Validates refund window compliance"),
        ("transaction_products.csv", "refund_amount", "Decimal (2 dp)", "Refund issued in USD upon cancellation (0.00 if active)", "0.00", ">= 0.00", False, "None", "Verifies refund calculation against cancellation policy"),

        # advisors.csv
        ("advisors.csv", "advisor_id", "String", "Unique F&I advisor identifier", "ADV001", "ADV001-ADV025", False, "Primary Key", "Links advisors to transactions and monthly metrics"),
        ("advisors.csv", "advisor_name", "String", "Fictional advisor full name", "Elena Mercer", "Fictional names", False, "None", "Human-readable identifier in audit dashboards"),
        ("advisors.csv", "store_id", "String", "Dealership store where advisor works", "STORE001", "STORE001-STORE005", False, "stores.csv", "Groups advisors for intra-store peer comparisons"),
        ("advisors.csv", "region", "String", "Region of the advisor's store", "West", "West, Midwest, South", False, "stores.csv", "Supports regional benchmarking"),
        ("advisors.csv", "experience_years", "Integer", "Years of F&I industry experience", "7", "1-14", False, "None", "Contextualizes pricing/conversion differences"),
        ("advisors.csv", "joining_date", "Date (YYYY-MM-DD)", "Fictional hire date at dealership", "2018-04-12", "YYYY-MM-DD", False, "None", "Validates advisor tenure prior to transactions"),
        ("advisors.csv", "employment_status", "String", "Current employment state", "Active", "Active, On Leave, Inactive", False, "None", "Tracks active workforce"),
        ("advisors.csv", "advisor_role", "String", "Job title within F&I department", "Senior F&I Manager", "Senior F&I Manager, F&I Advisor, F&I Specialist", False, "None", "Distinguishes seniority levels"),
        ("advisors.csv", "assigned_department", "String", "Assigned dealership department", "Finance & Insurance", "Finance & Insurance", False, "None", "Confirms departmental scope"),
        ("advisors.csv", "training_completed", "Boolean", "Whether annual F&I compliance training is completed", "True", "True, False", False, "None", "Flags compliance training gaps"),
        ("advisors.csv", "compliance_training_date", "Date (YYYY-MM-DD)", "Date of most recent compliance training (null if incomplete)", "2025-05-19", "YYYY-MM-DD", True, "None", "Audits training currency"),
        ("advisors.csv", "performance_period", "String", "Overall dataset evaluation window", "2025-10 to 2026-11", "2025-10 to 2026-11", False, "None", "Documents reporting horizon"),

        # stores.csv
        ("stores.csv", "store_id", "String", "Unique dealership store identifier", "STORE001", "STORE001-STORE005", False, "Primary Key", "Master identifier for dealership stores"),
        ("stores.csv", "store_name", "String", "Fictional dealership name", "Summit Valley Auto Mall", "Fictional names", False, "None", "Display name in store audit reports"),
        ("stores.csv", "region", "String", "Geographic region", "West", "West, Midwest, South", False, "None", "Groups stores into 3 regions"),
        ("stores.csv", "state", "String", "US state abbreviation", "CA", "CA, WA, IL, OH, TX", False, "None", "Supports state-level slicing"),
        ("stores.csv", "dealership_type", "String", "Store business format", "Franchise", "Franchise, Multi-Brand, Luxury Franchise", False, "None", "Contextualizes product mix differences"),
        ("stores.csv", "store_size", "String", "Relative store volume tier", "Large", "Large, Medium, Small", False, "None", "Explains transaction volume differences"),
        ("stores.csv", "opening_date", "Date (YYYY-MM-DD)", "Store opening date", "2014-05-12", "YYYY-MM-DD", False, "None", "Establishes store maturity"),
        ("stores.csv", "monthly_transaction_capacity", "Integer", "Target monthly retail vehicle volume", "120", "70-120", False, "None", "Used to weight realistic transaction distribution"),
        ("stores.csv", "active_status", "Boolean", "Whether store is currently operating", "True", "True, False", False, "None", "Filters active dealerships"),

        # customers.csv
        ("customers.csv", "customer_id", "String", "Unique fictional customer identifier", "CUST000001", "CUST######", False, "Primary Key", "Links repeat purchases without storing PII"),
        ("customers.csv", "customer_segment", "String", "Generic non-protected business buyer segment", "Standard Retail", "Standard Retail, Value-Focused, Commuter, Premium Enthusiast, Commercial Fleet", False, "None", "Supports non-PII fairness & behavioral comparisons"),
        ("customers.csv", "customer_type", "String", "Retail vs commercial buyer classification", "Individual", "Individual, Business", False, "None", "Distinguishes consumer vs fleet transactions"),
        ("customers.csv", "customer_relationship_duration", "Integer", "Months since initial dealership relationship (0 if new)", "0", "0-96", False, "None", "Captures returning-customer tenure"),
        ("customers.csv", "first_time_buyer", "Boolean", "True if first-time vehicle buyer", "False", "True, False", False, "None", "Provides buyer experience context"),
        ("customers.csv", "returning_customer", "Boolean", "True if repeat customer of the dealership network", "False", "True, False", False, "None", "Consistent with repeat transaction occurrences"),
        ("customers.csv", "customer_region", "String", "Customer's primary geographic region", "West", "West, Midwest, South", False, "None", "Allows cross-region shopping analysis"),

        # dealership_policies.csv
        ("dealership_policies.csv", "policy_id", "String", "Unique identifier for synthetic policy version", "POL001", "POL###", False, "Primary Key", "Uniquely identifies governing rule version"),
        ("dealership_policies.csv", "policy_name", "String", "Descriptive synthetic policy title", "Synthetic Demo Policy - Extended Warranty - STORE001 v1.0", "Free text", False, "None", "Clearly labels policy as synthetic demonstration rule"),
        ("dealership_policies.csv", "policy_category", "String", "Policy governance domain", "Pricing, Eligibility & Compliance", "Pricing, Eligibility & Compliance", False, "None", "Categorizes audit rules"),
        ("dealership_policies.csv", "store_id", "String", "Store governed by this policy", "STORE001", "STORE001-STORE005", False, "stores.csv", "Supports store-specific thresholds"),
        ("dealership_policies.csv", "product_type", "String", "F&I product type governed by this policy", "Extended Warranty", "5 canonical product types", False, "None", "Joins with transaction_products.product_type"),
        ("dealership_policies.csv", "effective_from", "Date (YYYY-MM-DD)", "First date policy version is effective (inclusive)", "2025-10-01", "YYYY-MM-DD", False, "None", "Matches transaction_date to active policy"),
        ("dealership_policies.csv", "effective_to", "Date (YYYY-MM-DD)", "Last date policy version is effective (inclusive)", "2026-03-31", "YYYY-MM-DD", False, "None", "Prevents overlapping or ambiguous rules"),
        ("dealership_policies.csv", "policy_version", "String", "Version identifier", "v1.0", "v1.0, v2.0", False, "None", "Supports version-over-version fairness/pricing controls"),
        ("dealership_policies.csv", "minimum_price", "Decimal (2 dp)", "Minimum permitted retail price without discount exception", "1133.00", "> 0.00", False, "None", "Evaluates below-minimum pricing anomalies"),
        ("dealership_policies.csv", "maximum_price", "Decimal (2 dp)", "Maximum permitted retail price cap in USD", "3759.50", "> minimum_price", False, "None", "Evaluates price-exceeds-maximum violations"),
        ("dealership_policies.csv", "approved_price_range", "String", "Formatted min-max approved range in USD", "1133.00-3759.50", "min-max", False, "None", "Human-readable policy price band"),
        ("dealership_policies.csv", "approval_required", "Boolean", "True if out-of-threshold pricing requires manager approval", "True", "True, False", False, "None", "Prevents flagging missing approvals where not required"),
        ("dealership_policies.csv", "approval_threshold", "Decimal (2 dp)", "Price threshold above which manager approval is required", "3347.50", "Between minimum_price and maximum_price", False, "None", "Triggers exception approval checks"),
        ("dealership_policies.csv", "consent_required", "Boolean", "True if documented customer consent is mandatory", "True", "True, False", False, "None", "Drives consent compliance rule"),
        ("dealership_policies.csv", "disclosure_required", "Boolean", "True if formal disclosure is mandatory under this version", "True", "True, False", False, "None", "Drives disclosure compliance rule (False on v1 Maintenance Plan)"),
        ("dealership_policies.csv", "eligibility_rule", "String", "Synthetic rule expression defining vehicle/financing eligibility", "financing_type in ['Loan','Lease'] AND ltv_ratio >= 0.70", "Rule expression", False, "None", "Machine- and human-readable eligibility logic"),
        ("dealership_policies.csv", "cancellation_rule", "String", "Synthetic demo cancellation & refund rule", "Synthetic demo rule: Full refund within 30 days...", "Rule text", False, "None", "Validates refund_amount compliance"),
        ("dealership_policies.csv", "policy_status", "String", "Lifecycle status of policy version", "Active", "Active, Superseded", False, "None", "Distinguishes current vs historical policy versions"),

        # consent_disclosures.csv
        ("consent_disclosures.csv", "consent_record_id", "String", "Unique identifier for consent/disclosure audit record", "CNS000001", "CNS######", False, "Primary Key", "Tracks audit trail for offered products"),
        ("consent_disclosures.csv", "transaction_product_id", "String", "Foreign key referencing offered transaction_product", "TXP000001", "TXP######", False, "transaction_products.csv", "Links consent/disclosure evidence to product"),
        ("consent_disclosures.csv", "consent_status", "String", "Status of customer consent capture", "Obtained", "Obtained, Declined, Missing, Pending", False, "None", "Detects unconsented product sales"),
        ("consent_disclosures.csv", "consent_timestamp", "Timestamp (ISO 8601)", "Timestamp consent was recorded (null if Missing)", "2026-03-14T14:32:11", "YYYY-MM-DDTHH:MM:SS", True, "None", "Detects timestamp ordering violations vs disclosure"),
        ("consent_disclosures.csv", "consent_method", "String", "Channel used to capture consent", "E-Signature", "E-Signature, Wet Signature, Verbal Recorded, None", False, "None", "Audits signature method"),
        ("consent_disclosures.csv", "disclosure_status", "String", "Status of required F&I disclosure delivery", "Provided", "Provided, Missing, Incomplete, Not Required", False, "None", "Detects missing required disclosures"),
        ("consent_disclosures.csv", "disclosure_timestamp", "Timestamp (ISO 8601)", "Timestamp disclosure was delivered (null if Missing/Not Required)", "2026-03-14T14:25:04", "YYYY-MM-DDTHH:MM:SS", True, "None", "Verifies disclosure occurred before consent"),
        ("consent_disclosures.csv", "disclosure_method", "String", "Delivery channel for disclosures", "Digital Portal", "Digital Portal, Paper Packet, In-Person Review, None", False, "None", "Supports channel audit"),
        ("consent_disclosures.csv", "customer_decision", "String", "Recorded customer decision on documentation", "Accepted", "Accepted, Declined, Cancelled, Undocumented", False, "None", "Cross-checks against product_status"),
        ("consent_disclosures.csv", "document_reference", "String", "Document archive reference ID (null if incomplete)", "DOC-2026-000001", "DOC-YYYY-######", True, "None", "Verifies document completeness"),
        ("consent_disclosures.csv", "digital_signature_status", "String", "Verification status of e-signature", "Verified", "Verified, Unsigned, Invalid, Not Applicable", False, "None", "Detects invalid or unsigned digital contracts"),
        ("consent_disclosures.csv", "documentation_status", "String", "Overall packet integrity classification", "Complete", "Complete, Incomplete, Missing, Inconsistent", False, "None", "Summarizes documentation audit status"),

        # exception_approvals.csv
        ("exception_approvals.csv", "exception_id", "String", "Unique identifier for pricing/policy exception request", "EXC000001", "EXC######", False, "Primary Key", "Tracks manager review of out-of-policy pricing"),
        ("exception_approvals.csv", "transaction_product_id", "String", "Foreign key referencing transaction_product", "TXP000045", "TXP######", False, "transaction_products.csv", "Links exception approval to product record"),
        ("exception_approvals.csv", "exception_type", "String", "Category of policy exception requested", "Price Above Threshold", "Price Above Threshold, Price Below Minimum, Eligibility Override, Bundle Discount Exception", False, "None", "Classifies exception triggers"),
        ("exception_approvals.csv", "requested_price", "Decimal (2 dp)", "Price submitted by advisor for approval in USD", "3395.00", "> 0.00", False, "None", "Compares requested vs approved vs billed prices"),
        ("exception_approvals.csv", "approved_price", "Decimal (2 dp)", "Price authorized by manager (null if Rejected/Missing/Pending)", "3395.00", "> 0.00", True, "None", "Verifies authorized amount"),
        ("exception_approvals.csv", "requested_by", "String", "Advisor ID requesting the exception", "ADV022", "ADV001-ADV025", False, "advisors.csv", "Tracks advisor exception request frequency"),
        ("exception_approvals.csv", "approved_by", "String", "Fictional manager ID reviewing request (null if Missing)", "MGR005", "MGR001-MGR005", True, "None", "Audits approving authority"),
        ("exception_approvals.csv", "approval_status", "String", "Decision outcome of exception request", "Approved", "Approved, Rejected, Pending, Missing", False, "None", "Flags rejected or missing approvals that proceeded"),
        ("exception_approvals.csv", "request_timestamp", "Timestamp (ISO 8601)", "Timestamp exception request was submitted", "2026-04-10T11:15:20", "YYYY-MM-DDTHH:MM:SS", False, "None", "Audit trail start time"),
        ("exception_approvals.csv", "approval_timestamp", "Timestamp (ISO 8601)", "Timestamp of decision (>= request_timestamp; null if Missing)", "2026-04-10T11:34:20", "YYYY-MM-DDTHH:MM:SS", True, "None", "Validates turnaround and approval timing"),
        ("exception_approvals.csv", "rejection_reason", "String", "Manager explanation when approval_status is Rejected", "Requested markup exceeds maximum policy ceiling", "Free text", True, "None", "Documents why exception was denied"),
        ("exception_approvals.csv", "exception_comments", "String", "Contextual notes on the exception request", "Standard manager-approved F&I pricing exception", "Free text", False, "None", "Provides audit context"),

        # advisor_monthly_performance.csv
        ("advisor_monthly_performance.csv", "performance_id", "String", "Unique key for advisor-month summary row", "PERF00001", "PERF#####", False, "Primary Key", "Tracks longitudinal advisor KPIs"),
        ("advisor_monthly_performance.csv", "advisor_id", "String", "Foreign key referencing advisor", "ADV001", "ADV001-ADV025", False, "advisors.csv", "Identifies advisor"),
        ("advisor_monthly_performance.csv", "store_id", "String", "Foreign key referencing advisor's store", "STORE001", "STORE001-STORE005", False, "stores.csv", "Enables store-level KPI comparisons"),
        ("advisor_monthly_performance.csv", "performance_month", "String (YYYY-MM)", "Calendar month of aggregated metrics", "2026-07", "2025-10 to 2026-11", False, "None", "Detects sudden month-over-month advisor shifts"),
        ("advisor_monthly_performance.csv", "total_transactions", "Integer", "Count of vehicle deals handled by advisor in month", "15", ">= 0", False, "transactions.csv", "Monthly deal volume"),
        ("advisor_monthly_performance.csv", "eligible_transactions", "Integer", "Count of deals with >= 1 eligible F&I product", "14", "0 to total_transactions", False, "transactions.csv", "Eligible opportunity base"),
        ("advisor_monthly_performance.csv", "products_offered", "Integer", "Total F&I products offered by advisor in month", "28", ">= 0", False, "transaction_products.csv", "Product presentation activity"),
        ("advisor_monthly_performance.csv", "products_purchased", "Integer", "Total F&I products purchased (incl. later cancelled) in month", "14", "0 to products_offered", False, "transaction_products.csv", "Product sales volume"),
        ("advisor_monthly_performance.csv", "total_product_revenue", "Decimal (2 dp)", "Sum of product_price for purchased products in USD", "18420.00", ">= 0.00", False, "transaction_products.csv", "Gross F&I revenue generated"),
        ("advisor_monthly_performance.csv", "average_product_price", "Decimal (2 dp)", "Mean product_price across purchased products in USD", "1315.71", ">= 0.00", False, "transaction_products.csv", "Detects advisor pricing elevation or spikes"),
        ("advisor_monthly_performance.csv", "gap_offer_rate", "Decimal (2 dp)", "Percentage of eligible GAP evaluations offered (0-100)", "83.33", "0.00-100.00", False, "transaction_products.csv", "Detects high/low GAP offer anomalies"),
        ("advisor_monthly_performance.csv", "gap_purchase_rate", "Decimal (2 dp)", "Percentage of eligible GAP evaluations purchased (0-100)", "41.67", "0.00-100.00", False, "transaction_products.csv", "Monitors GAP conversion rates"),
        ("advisor_monthly_performance.csv", "warranty_offer_rate", "Decimal (2 dp)", "Percentage of eligible Extended Warranty evaluations offered (0-100)", "90.91", "0.00-100.00", False, "transaction_products.csv", "Monitors Warranty offer parity"),
        ("advisor_monthly_performance.csv", "warranty_purchase_rate", "Decimal (2 dp)", "Percentage of eligible Extended Warranty evaluations purchased (0-100)", "45.45", "0.00-100.00", False, "transaction_products.csv", "Monitors Warranty conversion rates"),

        # test_ground_truth.csv
        ("test_ground_truth.csv", "test_case_id", "String", "Unique evaluation test-case identifier", "TC0001", "TC####", False, "Primary Key", "Benchmark key (excluded from model inputs)"),
        ("test_ground_truth.csv", "transaction_id", "String", "Foreign key referencing evaluated transaction", "TXN000120", "TXN######", False, "transactions.csv", "Maps evaluation result to source transaction"),
        ("test_ground_truth.csv", "transaction_product_id", "String", "Foreign key referencing evaluated transaction_product", "TXP000311", "TXP######", False, "transaction_products.csv", "Maps evaluation result to specific product line"),
        ("test_ground_truth.csv", "expected_engine", "String", "Primary FairDeal AI engine expected to evaluate case", "Rule-Based Compliance", "Rule-Based Compliance, ML Anomaly Detection, Fairness Analytics", False, "None", "Routes benchmark evaluation per engine"),
        ("test_ground_truth.csv", "scenario_type", "String", "High-level evaluation scenario category", "Compliance Violation", "Pricing Anomaly, Compliance Violation, Compliance Control Case, Advisor/Store Anomaly, Fairness Disparity, Fairness Legitimate Difference, Fairness Small Sample Safeguard", False, "None", "Groups precision/recall metrics by category"),
        ("test_ground_truth.csv", "injected_condition", "String", "Specific injected scenario or control condition identifier", "missing_consent", "Condition identifiers", False, "None", "Enables granular scenario-level evaluation"),
        ("test_ground_truth.csv", "expected_detection", "Boolean", "True if engine should flag; False for legitimate/control cases", "True", "True, False", False, "None", "Measures both detection recall and false-positive control"),
        ("test_ground_truth.csv", "expected_severity", "String", "Expected alert severity (None when expected_detection=False)", "Critical", "Critical, High, Medium, Low, None", False, "None", "Evaluates severity calibration"),
        ("test_ground_truth.csv", "explanation", "String", "Human-readable audit rationale for expected outcome", "Product purchased where policy requires consent...", "Free text", False, "None", "Supports explainability validation"),

        # data_dictionary.csv
        ("data_dictionary.csv", "file_name", "String", "Name of the dataset CSV file", "transactions.csv", "CSV file names", False, "None", "Organizes schema documentation by table"),
        ("data_dictionary.csv", "column_name", "String", "Exact column header in the CSV file", "transaction_id", "Column names", False, "None", "Identifies documented field"),
        ("data_dictionary.csv", "data_type", "String", "Logical data type and formatting standard", "String", "String, Integer, Decimal (2 dp), Boolean, Date (YYYY-MM-DD), Timestamp (ISO 8601)", False, "None", "Guides schema validation"),
        ("data_dictionary.csv", "description", "String", "Clear explanation of what the field represents", "Unique identifier...", "Free text", False, "None", "Onboarding and governance documentation"),
        ("data_dictionary.csv", "example_value", "String", "Representative synthetic value", "TXN000001", "Free text", False, "None", "Illustrates expected formatting"),
        ("data_dictionary.csv", "allowed_values", "String", "Domain constraints or valid categories", "TXN######", "Free text", False, "None", "Defines data quality assertions"),
        ("data_dictionary.csv", "nullable", "Boolean", "Whether null/empty values are structurally valid", "False", "True, False", False, "None", "Distinguishes structural nulls from missing-data errors"),
        ("data_dictionary.csv", "related_table", "String", "Primary Key marker or referenced foreign-key table", "Primary Key", "Primary Key, None, or CSV filename", False, "None", "Documents relational ER structure"),
        ("data_dictionary.csv", "business_purpose", "String", "How the field is used by FairDeal AI engines", "Links vehicle sale...", "Free text", False, "None", "Connects schema to analytics use cases"),
    ]
    return pd.DataFrame(
        specs,
        columns=[
            "file_name",
            "column_name",
            "data_type",
            "description",
            "example_value",
            "allowed_values",
            "nullable",
            "related_table",
            "business_purpose",
        ],
    )


def validate_and_build_report(datasets: dict[str, pd.DataFrame]) -> str:
    """Run exhaustive integrity, consistency, FK, and scenario checks and build the validation report."""
    txns = datasets["transactions"]
    tp = datasets["transaction_products"]
    advisors = datasets["advisors"]
    stores = datasets["stores"]
    customers = datasets["customers"]
    policies = datasets["dealership_policies"]
    consent = datasets["consent_disclosures"]
    exceptions = datasets["exception_approvals"]
    perf = datasets["advisor_monthly_performance"]
    gt = datasets["test_ground_truth"]
    ddict = datasets["data_dictionary"]

    # 1. Primary Key Uniqueness Checks
    pk_checks = {
        "stores.csv (store_id)": stores["store_id"].duplicated().sum(),
        "advisors.csv (advisor_id)": advisors["advisor_id"].duplicated().sum(),
        "customers.csv (customer_id)": customers["customer_id"].duplicated().sum(),
        "dealership_policies.csv (policy_id)": policies["policy_id"].duplicated().sum(),
        "transactions.csv (transaction_id)": txns["transaction_id"].duplicated().sum(),
        "transaction_products.csv (transaction_product_id)": tp["transaction_product_id"].duplicated().sum(),
        "consent_disclosures.csv (consent_record_id)": consent["consent_record_id"].duplicated().sum(),
        "exception_approvals.csv (exception_id)": exceptions["exception_id"].duplicated().sum(),
        "advisor_monthly_performance.csv (performance_id)": perf["performance_id"].duplicated().sum(),
        "test_ground_truth.csv (test_case_id)": gt["test_case_id"].duplicated().sum(),
    }

    # 2. Foreign Key Checks
    fk_checks = {
        "advisors.store_id -> stores.store_id": int((~advisors["store_id"].isin(stores["store_id"])).sum()),
        "transactions.customer_id -> customers.customer_id": int((~txns["customer_id"].isin(customers["customer_id"])).sum()),
        "transactions.store_id -> stores.store_id": int((~txns["store_id"].isin(stores["store_id"])).sum()),
        "transactions.advisor_id -> advisors.advisor_id": int((~txns["advisor_id"].isin(advisors["advisor_id"])).sum()),
        "transaction_products.transaction_id -> transactions.transaction_id": int((~tp["transaction_id"].isin(txns["transaction_id"])).sum()),
        "consent_disclosures.transaction_product_id -> transaction_products.transaction_product_id": int((~consent["transaction_product_id"].isin(tp["transaction_product_id"])).sum()),
        "exception_approvals.transaction_product_id -> transaction_products.transaction_product_id": int((~exceptions["transaction_product_id"].isin(tp["transaction_product_id"])).sum()),
        "exception_approvals.requested_by -> advisors.advisor_id": int((~exceptions["requested_by"].isin(advisors["advisor_id"])).sum()),
        "advisor_monthly_performance.advisor_id -> advisors.advisor_id": int((~perf["advisor_id"].isin(advisors["advisor_id"])).sum()),
        "advisor_monthly_performance.store_id -> stores.store_id": int((~perf["store_id"].isin(stores["store_id"])).sum()),
        "test_ground_truth.transaction_id -> transactions.transaction_id": int((~gt["transaction_id"].isin(txns["transaction_id"])).sum()),
        "test_ground_truth.transaction_product_id -> transaction_products.transaction_product_id": int((~gt["transaction_product_id"].isin(tp["transaction_product_id"])).sum()),
    }

    # Advisor-to-store consistency check on transactions
    adv_store_map = advisors.set_index("advisor_id")["store_id"].to_dict()
    adv_store_mismatches = int((txns["advisor_id"].map(adv_store_map) != txns["store_id"]).sum())

    # 3. Product Status Consistency Checks
    purch_and_declined = int((tp["product_purchased"] & tp["product_declined"]).sum())
    purch_and_not_offered = int((tp["product_purchased"] & tp["product_not_offered"]).sum())
    declined_and_not_offered = int((tp["product_declined"] & tp["product_not_offered"]).sum())
    sum_flags_not_one = int(
        (tp["product_purchased"].astype(int) + tp["product_declined"].astype(int) + tp["product_not_offered"].astype(int) != 1).sum()
    )
    offered_mismatch = int((tp["product_offered"] != (tp["product_purchased"] | tp["product_declined"])).sum())
    negative_prices = int((tp["product_price"].dropna() < 0).sum())
    negative_refunds = int((tp["refund_amount"] < 0).sum())
    refund_without_cancel = int(((tp["refund_amount"] > 0) & (tp["cancellation_status"] == "Not Cancelled")).sum())

    # Approval timestamp before request timestamp check
    valid_appr = exceptions.dropna(subset=["approval_timestamp"])
    appr_before_req = int((valid_appr["approval_timestamp"] < valid_appr["request_timestamp"]).sum())

    # 4. Policy Effective-Date Validation
    policy_lookup = build_policy_lookup(policies)
    tp_txn = tp.merge(txns[["transaction_id", "store_id", "transaction_date"]], on="transaction_id", how="left")
    unmatched_policies = 0
    ambiguous_policies = 0
    for _, row in tp_txn.iterrows():
        cands = policy_lookup.get((row["store_id"], row["product_type"]), [])
        matches = [p for p in cands if p["effective_from"] <= row["transaction_date"] <= p["effective_to"]]
        if len(matches) == 0:
            unmatched_policies += 1
        elif len(matches) > 1:
            ambiguous_policies += 1

    # 5. Scenario & Transaction Breakdown Counts
    # Map ground truth scenarios onto transaction_ids
    gt_flagged = gt[gt["expected_detection"] == True]
    compliance_txns = int(gt_flagged[gt_flagged["scenario_type"] == "Compliance Violation"]["transaction_id"].nunique())
    pricing_txns = int(gt_flagged[gt_flagged["scenario_type"] == "Pricing Anomaly"]["transaction_id"].nunique())
    fairness_txns = int(gt[gt["expected_engine"] == "Fairness Analytics"]["transaction_id"].nunique())
    advisor_anomaly_txns = int(gt_flagged[gt_flagged["scenario_type"] == "Advisor/Store Anomaly"]["transaction_id"].nunique())
    any_flagged_txns = set(gt_flagged["transaction_id"].unique())
    normal_txns = int(len(txns) - len(any_flagged_txns))

    # Build report text
    lines: list[str] = []
    lines.append("========================================================================")
    lines.append("FAIRDEAL AI - SYNTHETIC DATASET VALIDATION REPORT")
    lines.append("========================================================================")
    lines.append(f"Generated At (UTC): {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"Random Seed: {SEED}")
    lines.append("Currency: USD (All policies and entities are strictly fictional)")
    lines.append("")
    lines.append("1. DATASET VOLUME SUMMARY")
    lines.append("------------------------------------------------------------------------")
    lines.append(f"Total vehicle transactions         : {len(txns)}")
    lines.append(f"Total transaction-product records  : {len(tp)}")
    lines.append(f"Number of stores                   : {len(stores)}")
    lines.append(f"Number of advisors                 : {len(advisors)}")
    lines.append(f"Number of customers                : {len(customers)}")
    lines.append(f"Number of policy versions          : {len(policies)}")
    lines.append(f"Number of consent/disclosure rows  : {len(consent)}")
    lines.append(f"Number of exception approval rows  : {len(exceptions)}")
    lines.append(f"Advisor monthly performance rows   : {len(perf)}")
    lines.append(f"Test ground-truth records          : {len(gt)}")
    lines.append(f"Data dictionary rows               : {len(ddict)}")
    lines.append("")
    lines.append("2. PRODUCT CATEGORY COUNTS (transaction_products.csv)")
    lines.append("------------------------------------------------------------------------")
    for cat, cnt in tp["product_category"].value_counts().items():
        lines.append(f"  {cat:<30s}: {cnt}")
    lines.append("")
    lines.append("3. MISSING VALUE COUNTS PER FILE")
    lines.append("------------------------------------------------------------------------")
    for fname, df in datasets.items():
        null_cols = df.isna().sum()
        non_zero = null_cols[null_cols > 0]
        if len(non_zero) == 0:
            lines.append(f"  {fname}.csv: 0 missing values")
        else:
            details = ", ".join(f"{col}={int(val)}" for col, val in non_zero.items())
            lines.append(f"  {fname}.csv: {details}")
    lines.append("")
    lines.append("4. DUPLICATE PRIMARY KEY CHECKS")
    lines.append("------------------------------------------------------------------------")
    for label, dup_cnt in pk_checks.items():
        status = "PASS" if dup_cnt == 0 else f"FAIL ({dup_cnt})"
        lines.append(f"  {label:<55s}: {status}")
    lines.append("")
    lines.append("5. FOREIGN-KEY & RELATIONAL VALIDATION")
    lines.append("------------------------------------------------------------------------")
    for label, err_cnt in fk_checks.items():
        status = "PASS" if err_cnt == 0 else f"FAIL ({err_cnt})"
        lines.append(f"  {label:<68s}: {status}")
    lines.append(f"  {'transactions advisor->store match':<68s}: {'PASS' if adv_store_mismatches == 0 else f'FAIL ({adv_store_mismatches})'}")
    lines.append("")
    lines.append("6. PRODUCT STATUS & LOGICAL CONSISTENCY CHECKS")
    lines.append("------------------------------------------------------------------------")
    lines.append(f"  Purchased AND Declined contradictions   : {purch_and_declined}")
    lines.append(f"  Purchased AND Not Offered contradictions: {purch_and_not_offered}")
    lines.append(f"  Declined AND Not Offered contradictions : {declined_and_not_offered}")
    lines.append(f"  Mutually exclusive flag violations      : {sum_flags_not_one}")
    lines.append(f"  Offered flag vs outcome mismatches      : {offered_mismatch}")
    lines.append(f"  Negative product_price values           : {negative_prices}")
    lines.append(f"  Negative refund_amount values           : {negative_refunds}")
    lines.append(f"  Refunds without cancellation record     : {refund_without_cancel}")
    lines.append(f"  Approval timestamp < Request timestamp  : {appr_before_req}")
    lines.append("")
    lines.append("7. POLICY EFFECTIVE-DATE VALIDATION")
    lines.append("------------------------------------------------------------------------")
    lines.append(f"  Records with no matching effective policy : {unmatched_policies}")
    lines.append(f"  Records with ambiguous overlapping policy : {ambiguous_policies}")
    lines.append("  Policy coverage check                     : " + ("PASS" if unmatched_policies == 0 and ambiguous_policies == 0 else "FAIL"))
    lines.append("")
    lines.append("8. SCENARIO & TEST CASE BREAKDOWN")
    lines.append("------------------------------------------------------------------------")
    lines.append(f"  Total deliberately logged test cases           : {len(gt)}")
    lines.append(f"    - Expected detections (True)                 : {int((gt['expected_detection'] == True).sum())}")
    lines.append(f"    - Control / legitimate / safeguard (False)   : {int((gt['expected_detection'] == False).sum())}")
    lines.append(f"  Normal (non-flagged) transactions              : {normal_txns}")
    lines.append(f"  Transactions with compliance violations        : {compliance_txns}")
    lines.append(f"  Transactions with pricing anomalies            : {pricing_txns}")
    lines.append(f"  Transactions with fairness test cases          : {fairness_txns}")
    lines.append(f"  Transactions logged for advisor/store anomalies: {advisor_anomaly_txns}")
    lines.append("")
    lines.append("  Test Cases by Injected Condition:")
    for cond, cnt in gt["injected_condition"].value_counts().items():
        lines.append(f"    {cond:<44s}: {cnt}")
    lines.append("========================================================================")

    # Hard assertions to fail fast if any structural invariant breaks
    expected_dict_cols = {(f"{name}.csv", col) for name, df in datasets.items() for col in df.columns}
    actual_dict_cols = set(zip(ddict["file_name"], ddict["column_name"]))
    assert expected_dict_cols == actual_dict_cols, (
        f"Data dictionary mismatch: missing={expected_dict_cols - actual_dict_cols}, "
        f"extra={actual_dict_cols - expected_dict_cols}"
    )
    assert all(v == 0 for v in pk_checks.values()), f"Duplicate PKs found: {pk_checks}"
    assert all(v == 0 for v in fk_checks.values()), f"FK errors found: {fk_checks}"
    assert adv_store_mismatches == 0, "Advisor-store mismatches detected"
    assert purch_and_declined == 0 and purch_and_not_offered == 0 and declined_and_not_offered == 0
    assert sum_flags_not_one == 0 and offered_mismatch == 0
    assert negative_prices == 0 and negative_refunds == 0 and refund_without_cancel == 0
    assert appr_before_req == 0
    assert unmatched_policies == 0 and ambiguous_policies == 0

    return "\n".join(lines) + "\n"


def save_outputs(datasets: dict[str, pd.DataFrame], report_text: str) -> None:
    """Save all CSV datasets and the validation report to fairdeal_dataset/."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for name, df in datasets.items():
        path = os.path.join(OUTPUT_DIR, f"{name}.csv")
        # Format all floating columns consistently to 2 decimal places
        df.to_csv(path, index=False, float_format="%.2f")

    report_path = os.path.join(OUTPUT_DIR, "dataset_validation_report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_text)


def main() -> None:
    py_rng, np_rng, faker_inst = set_seeds(SEED)
    datasets = build_datasets(py_rng, np_rng, faker_inst)
    report_text = validate_and_build_report(datasets)
    save_outputs(datasets, report_text)
    print(report_text)


if __name__ == "__main__":
    main()
