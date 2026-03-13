import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(
    page_title="PAIP Water Bill Calculator",
    page_icon="💧",
    layout="centered"
)

# =========================================================
# Pahang tariff data
# =========================================================
TARIFFS = {
    "DOMESTIK (METER INDIVIDU)": {
        "type": "block",
        "minimum_charge": 8.00,
        "blocks": [
            {"label": "0–20 m³", "max_usage": 20, "rate": 0.80},
            {"label": ">20–35 m³", "max_usage": 35, "rate": 1.52},
            {"label": ">35 m³", "max_usage": None, "rate": 1.98},
        ],
    },
    "DOMESTIK (METER PUKAL)": {
        "type": "flat",
        "minimum_charge": 17.20,
        "rate": 1.72,
    },
    "BUKAN DOMESTIK": {
        "type": "block",
        "minimum_charge": 30.00,
        "blocks": [
            {"label": "0–35 m³", "max_usage": 35, "rate": 2.02},
            {"label": ">35 m³", "max_usage": None, "rate": 2.67},
        ],
    },
    "RUMAH IBADAT DAN INSTITUSI KEBAJIKAN": {
        "type": "flat",
        "minimum_charge": 8.20,
        "rate": 0.82,
    },
    "PERKAPALAN": {
        "type": "flat",
        "minimum_charge": 80.30,
        "rate": 8.03,
    },
    "PUSAT DATA": {
        "type": "flat",
        "minimum_charge": 53.30,
        "rate": 5.33,
    },
}

# =========================================================
# Utility functions
# =========================================================
def format_rm(value: float) -> str:
    return f"RM {value:,.2f}"

def validate_usage(usage: float) -> None:
    if usage < 0:
        raise ValueError("Water usage cannot be negative.")

def calculate_block_tariff(usage: float, tariff_config: dict) -> dict:
    validate_usage(usage)

    blocks = tariff_config["blocks"]
    minimum_charge = tariff_config["minimum_charge"]

    breakdown = []
    remaining_usage = usage
    previous_limit = 0.0
    subtotal = 0.0

    for block in blocks:
        block_label = block["label"]
        block_max = block["max_usage"]
        block_rate = block["rate"]

        if remaining_usage <= 0:
            break

        if block_max is None:
            units_in_block = remaining_usage
        else:
            block_width = block_max - previous_limit
            units_in_block = min(remaining_usage, block_width)

        charge = units_in_block * block_rate
        subtotal += charge

        breakdown.append({
            "Block": block_label,
            "Usage (m³)": round(units_in_block, 2),
            "Rate (RM/m³)": round(block_rate, 2),
            "Charge (RM)": round(charge, 2),
        })

        remaining_usage -= units_in_block

        if block_max is not None:
            previous_limit = block_max

    final_total = max(subtotal, minimum_charge)
    minimum_applied = final_total > subtotal

    return {
        "subtotal": round(subtotal, 2),
        "minimum_charge": round(minimum_charge, 2),
        "total": round(final_total, 2),
        "minimum_applied": minimum_applied,
        "breakdown": breakdown,
    }

def calculate_flat_tariff(usage: float, tariff_config: dict) -> dict:
    validate_usage(usage)

    rate = tariff_config["rate"]
    minimum_charge = tariff_config["minimum_charge"]

    subtotal = usage * rate
    final_total = max(subtotal, minimum_charge)
    minimum_applied = final_total > subtotal

    breakdown = [{
        "Block": "Flat Rate",
        "Usage (m³)": round(usage, 2),
        "Rate (RM/m³)": round(rate, 2),
        "Charge (RM)": round(subtotal, 2),
    }]

    return {
        "subtotal": round(subtotal, 2),
        "minimum_charge": round(minimum_charge, 2),
        "total": round(final_total, 2),
        "minimum_applied": minimum_applied,
        "breakdown": breakdown,
    }

def calculate_bill(category: str, usage: float) -> dict:
    tariff_config = TARIFFS[category]

    if tariff_config["type"] == "block":
        return calculate_block_tariff(usage, tariff_config)
    if tariff_config["type"] == "flat":
        return calculate_flat_tariff(usage, tariff_config)

    raise ValueError(f"Unsupported tariff type for category: {category}")

# =========================================================
# Styling
# =========================================================
st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1000px;
}

/* Blue info boxes */
.metric-box {
    background: #F3F8FF;
    border: 1px solid #CFE2FF;
    border-radius: 18px;
    padding: 18px 22px;
    min-height: 118px;
    display: flex;
    flex-direction: column;
    justify-content: center;
}

.metric-label {
    font-size: 15px;
    color: #5B6472 !important;
    margin-bottom: 8px;
}

.metric-value {
    font-size: 30px;
    font-weight: 800;
    color: #1D5FD0 !important;
    line-height: 1.2;
}

.final-amount-box {
    background: #F3F8FF;
    border: 1px solid #CFE2FF;
    border-radius: 18px;
    padding: 22px;
    margin-top: 14px;
}

.final-amount-label {
    font-size: 15px;
    color: #5B6472 !important;
    margin-bottom: 8px;
}

.final-amount-value {
    font-size: 38px;
    font-weight: 800;
    color: #1D5FD0 !important;
    line-height: 1.2;
}

/* =========================
   TOOLTIP ? ICON
   ========================= */

button[data-testid="stTooltipIcon"] {
    background: white !important;
    border: none !important;
    box-shadow: none !important;
}

button[data-testid="stTooltipIcon"] svg {
    fill: #1F2937 !important;
    color: #1F2937 !important;
}

button[data-testid="stTooltipIcon"]:hover {
    background: #F3F4F6 !important;
}

</style>
""", unsafe_allow_html=True)

# =========================================================
# UI
# =========================================================

st.title("PAIP Water Bill Calculator")

with st.form("bill_calculator_form"):

    category = st.selectbox(
        "Select tariff category",
        options=list(TARIFFS.keys())
    )

    usage = st.number_input(
        "Water usage (m³)",
        min_value=0.0,
        step=1.0,
        value=0.0,
        help="Enter the total monthly water consumption in cubic meters (m³)."
    )

    submitted = st.form_submit_button("Calculate Bill")

if submitted:

    result = calculate_bill(category, usage)

    st.subheader("Result Summary")

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Water Usage", f"{usage:.2f} m³")

    with col2:
        st.metric("Total Bill", format_rm(result["total"]))

    st.subheader("Bill Breakdown")

    breakdown_df = pd.DataFrame(result["breakdown"])
    st.dataframe(breakdown_df)

    st.write("Minimum Charge:", format_rm(result["minimum_charge"]))

    if result["minimum_applied"]:
        st.warning("Minimum charge applied because calculated amount is below the minimum charge.")
    else:
        st.info("Minimum charge not applied.")
