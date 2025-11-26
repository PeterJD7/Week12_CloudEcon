import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Serverless Cost Analyzer", layout="wide")

st.title("☁️ Serverless Cost Optimization Dashboard")

uploaded = st.file_uploader("Upload your dataset (.csv)", type=["csv"])

if uploaded:
    # --------------------------------------------
    # FIX CSV (quoted header row problem)
    # --------------------------------------------
    raw_df = pd.read_csv(uploaded, header=None)

    header_row = raw_df.iloc[0, 0]
    headers = [h.strip().replace('"', "") for h in header_row.split(",")]

    data_rows = raw_df.iloc[1:, 0].tolist()
    split_data = [row.split(",") for row in data_rows]

    df = pd.DataFrame(split_data, columns=headers)

    # --------------------------------------------
    # Convert numeric columns
    # --------------------------------------------
    numeric_cols = [
        "InvocationsPerMonth",
        "AvgDurationMs",
        "MemoryMB",
        "ColdStartRate",
        "ProvisionedConcurrency",
        "GBSeconds",
        "DataTransferGB",
        "CostUSD",
    ]

    df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric, errors="coerce")
    st.success("CSV parsed successfully!")

    st.write("Detected columns:", df.columns.tolist())

    # --------------------------------------------
    # Rename columns safely
    # --------------------------------------------
    expected_cols = {
        "FunctionName": ["FunctionName"],
        "Environment": ["Environment"],
        "InvocationsPerMonth": ["InvocationsPerMonth"],
        "AvgDurationMs": ["AvgDurationMs"],
        "MemoryMB": ["MemoryMB"],
        "ColdStartRate": ["ColdStartRate"],
        "ProvisionedConcurrency": ["ProvisionedConcurrency"],
        "GBSeconds": ["GBSeconds"],
        "DataTransferGB": ["DataTransferGB"],
        "CostUSD": ["CostUSD"],
    }

    final_cols = {}
    for desired, options in expected_cols.items():
        for opt in options:
            if opt in df.columns:
                final_cols[desired] = opt

    df = df.rename(columns=final_cols)
    st.success("Dataset loaded and cleaned successfully!")

    # ======================================================
    # EXERCISE 1 — TOP COST CONTRIBUTORS
    # ======================================================
    st.header("Exercise 1: Identify Top Cost Contributors")

    df1 = df.sort_values("CostUSD", ascending=False)
    df1["CumulativeCost"] = df1["CostUSD"].cumsum()
    df1["CumulativePct"] = df1["CumulativeCost"] / df1["CostUSD"].sum()

    top_80 = df1[df1["CumulativePct"] <= 0.8]

    st.subheader("Functions Contributing 80% of Total Cost")
    st.dataframe(top_80)

    fig = px.scatter(
        df,
        x="InvocationsPerMonth",
        y="CostUSD",
        hover_name="FunctionName",
        title="Cost vs Invocation Frequency",
        trendline="ols"
    )
    st.plotly_chart(fig, use_container_width=True)

    # ======================================================
    # EXERCISE 2 — MEMORY RIGHT-SIZING
    # ======================================================
    st.header("Exercise 2: Memory Right-Sizing")

    low_duration = df[df["AvgDurationMs"] < 80]
    high_memory = low_duration[low_duration["MemoryMB"] > 512]

    st.subheader("Potential Overprovisioned Memory Functions")
    st.dataframe(high_memory)

    df2 = df.copy()
    df2["MemoryMB_New"] = df2["MemoryMB"] * 0.5
    df2["PredictedCost"] = df2["CostUSD"] * 0.5

    st.subheader("Estimated Cost Reduction (50% Memory Reduction)")
    st.dataframe(df2[["FunctionName", "MemoryMB", "MemoryMB_New", "CostUSD", "PredictedCost"]])

    # ======================================================
    # EXERCISE 3 — PROVISIONED CONCURRENCY
    # ======================================================
    st.header("Exercise 3: Provisioned Concurrency Optimization")

    pc_df = df[df["ProvisionedConcurrency"] > 0]

    pc_df["PC_Optimization_Recommended"] = pc_df.apply(
        lambda r: "Reduce/Remove" if r["ColdStartRate"] == 0 else "Keep",
        axis=1
    )

    st.dataframe(pc_df[["FunctionName", "ColdStartRate", "ProvisionedConcurrency", "PC_Optimization_Recommended"]])

    fig = px.scatter(
        pc_df,
        x="ProvisionedConcurrency",
        y="ColdStartRate",
        hover_name="FunctionName",
        title="Cold Start Rate vs Provisioned Concurrency"
    )
    st.plotly_chart(fig, use_container_width=True)

    # ======================================================
    # EXERCISE 4 — UNUSED WORKLOADS
    # ======================================================
    st.header("Exercise 4: Detect Unused or Low-Value Workloads")

    total_invocations = df["InvocationsPerMonth"].sum()
    df4 = df.copy()
    df4["InvocationPct"] = df4["InvocationsPerMonth"] / total_invocations

    unused = df4[(df4["InvocationPct"] < 0.01) & (df4["CostUSD"] > df["CostUSD"].median())]

    st.subheader("Low-Invocation, High-Cost Functions")
    st.dataframe(unused)

    # ======================================================
    # EXERCISE 5 — COST FORECASTING MODEL
    # ======================================================
    st.header("Exercise 5: Cost Forecasting")

    coef = 0.0000000002

    df5 = df.copy()
    df5["PredictedCost"] = (
        df5["InvocationsPerMonth"]
        * df5["AvgDurationMs"]
        * (df5["MemoryMB"] / 1024)
        * coef
        + df5["DataTransferGB"] * 0.09
    )

    st.dataframe(df5[["FunctionName", "CostUSD", "PredictedCost"]])

    fig = px.scatter(
        df5,
        x="CostUSD",
        y="PredictedCost",
        hover_name="FunctionName",
        title="Actual vs Predicted Cost"
    )
    st.plotly_chart(fig, use_container_width=True)

    # ======================================================
    # EXERCISE 6 — CONTAINERIZATION CANDIDATES
    # ======================================================
    st.header("Exercise 6: Spot Workloads for Containerization")

    df6 = df[
        (df["AvgDurationMs"] > 3000)
        | (df["MemoryMB"] > 2048)
        | (df["InvocationsPerMonth"] < 5000)
    ]

    st.subheader("Containerization Candidates")
    st.dataframe(df6[["FunctionName", "AvgDurationMs", "MemoryMB", "InvocationsPerMonth"]])

    st.success("Analysis complete!")

else:
    st.info("Upload a CSV file to begin analysis.")
