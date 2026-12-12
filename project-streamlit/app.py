import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

# ==============================================================================
# 1. PAGE CONFIG & SESSION INITIALIZATION
# ==============================================================================
st.set_page_config(
    page_title="Nexus Intelligence Suite",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==============================================================================
# 2. CACHED DATA & ML ENGINES
# ==============================================================================
@st.cache_data(ttl=3600)
def generate_enterprise_data(rows: int = 500, seed: int = 42) -> pd.DataFrame:
    """Generates realistic SaaS/Enterprise revenue & customer health telemetry."""
    rng = np.random.default_rng(seed)

    dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=rows, freq="6h")
    regions = rng.choice(["North America", "Europe", "APAC", "LATAM"], size=rows, p=[0.4, 0.3, 0.2, 0.1])
    tiers = rng.choice(["Starter", "Growth", "Enterprise"], size=rows, p=[0.45, 0.35, 0.20])

    tier_base = {"Starter": 299, "Growth": 1499, "Enterprise": 6500}
    base_mrr = np.array([tier_base[t] for t in tiers], dtype=float)
    mrr = np.round(base_mrr * rng.normal(1.0, 0.12, size=rows), 2)

    support_tickets = rng.poisson(lam=2.5, size=rows)
    usage_score = np.clip(rng.normal(74, 18, size=rows) - support_tickets * 3.2, 5, 100).round(1)
    nps_score = np.clip((usage_score - 50) * 1.6 + rng.normal(0, 15, size=rows), -100, 100).round(0)

    churn_logit = -2.2 - 0.045 * (usage_score - 50) + 0.35 * support_tickets
    churn_prob = 1 / (1 + np.exp(-churn_logit))
    churned = rng.binomial(1, churn_prob).astype(bool)

    return pd.DataFrame({
        "transaction_id": [f"TXN-{10000 + i}" for i in range(rows)],
        "timestamp": dates,
        "region": regions,
        "plan_tier": tiers,
        "mrr": mrr,
        "usage_score": usage_score,
        "support_tickets": support_tickets,
        "nps_score": nps_score,
        "churned": churned,
    })


def compute_kpis(df: pd.DataFrame) -> dict:
    """Calculates executive metrics from the active dataframe."""
    if df.empty:
        return {"total_mrr": 0.0, "avg_usage": 0.0, "churn_rate": 0.0, "at_risk_mrr": 0.0}

    total_mrr = float(df["mrr"].sum()) if "mrr" in df.columns else 0.0
    avg_usage = float(df["usage_score"].mean()) if "usage_score" in df.columns else 0.0
    churn_rate = float(df["churned"].mean() * 100) if "churned" in df.columns else 0.0
    at_risk_mrr = float(df.loc[df["churned"], "mrr"].sum()) if {"churned", "mrr"}.issubset(df.columns) else 0.0

    return {
        "total_mrr": total_mrr,
        "avg_usage": avg_usage,
        "churn_rate": churn_rate,
        "at_risk_mrr": at_risk_mrr,
    }


@st.cache_resource
def train_churn_model(df: pd.DataFrame, n_estimators: int = 120, max_depth: int = 6):
    """Trains a Scikit-Learn Random Forest pipeline and caches the fitted resource."""
    features = ["region", "plan_tier", "mrr", "usage_score", "support_tickets", "nps_score"]
    X = df[features]
    y = df["churned"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), ["region", "plan_tier"]),
            ("num", "passthrough", ["mrr", "usage_score", "support_tickets", "nps_score"]),
        ]
    )

    pipeline = Pipeline(
        steps=[
            ("prep", preprocessor),
            ("clf", RandomForestClassifier(n_estimators=n_estimators, max_depth=max_depth, random_state=42)),
        ]
    )

    pipeline.fit(X_train, y_train)
    preds = pipeline.predict(X_test)
    probs = pipeline.predict_proba(X_test)[:, 1]

    metrics = {
        "accuracy": float(accuracy_score(y_test, preds)),
        "roc_auc": float(roc_auc_score(y_test, probs)),
    }

    ohe_names = pipeline.named_steps["prep"].named_transformers_["cat"].get_feature_names_out(["region", "plan_tier"])
    all_names = list(ohe_names) + ["mrr", "usage_score", "support_tickets", "nps_score"]
    importances = pd.DataFrame({
        "Feature": all_names,
        "Importance": pipeline.named_steps["clf"].feature_importances_,
    }).sort_values("Importance", ascending=False)

    return pipeline, metrics, importances


def answer_data_question(prompt: str, data: pd.DataFrame) -> str:
    """Deterministic pandas query engine (swap in OpenAI/Gemini API here if desired)."""
    q = prompt.lower()
    kpis = compute_kpis(data)

    if any(w in q for w in ["revenue", "mrr", "sales", "total"]):
        by_tier = data.groupby("plan_tier")["mrr"].sum().to_dict() if {"plan_tier", "mrr"}.issubset(data.columns) else {}
        breakdown = ", ".join([f"**{k}**: ${v:,.0f}" for k, v in by_tier.items()])
        return f"Total active MRR across **{len(data):,}** records is **${kpis['total_mrr']:,.2f}**.\n\nBreakdown by tier: {breakdown}."

    if any(w in q for w in ["churn", "risk", "cancel"]):
        return (
            f"The overall churn rate is **{kpis['churn_rate']:.1f}%**, representing "
            f"**${kpis['at_risk_mrr']:,.2f}** in at-risk MRR. High support ticket volume (>4) "
            f"and usage scores below 45 are the strongest churn indicators."
        )

    if any(w in q for w in ["region", "where", "country", "geo"]):
        if {"region", "mrr"}.issubset(data.columns):
            top = data.groupby("region")["mrr"].agg(["count", "sum"]).sort_values("sum", ascending=False)
            lines = [f"- **{idx}**: ${row['sum']:,.0f} ({int(row['count'])} accounts)" for idx, row in top.iterrows()]
            return "Here is the regional performance ranking:\n\n" + "\n".join(lines)

    if any(w in q for w in ["top", "biggest", "largest", "highest"]):
        if "mrr" in data.columns:
            top5 = data.nlargest(5, "mrr")
            return f"Here are the top 5 accounts by MRR:\n\n{top5.to_markdown(index=False)}"

    return (
        f"Your active dataset contains **{len(data):,} rows** and **{len(data.columns)} columns** "
        f"(`{', '.join(data.columns[:6])}`). Try asking about *total MRR*, *churn risk*, *regions*, or *top accounts*."
    )


if "active_df" not in st.session_state:
    st.session_state["active_df"] = generate_enterprise_data(rows=500)

if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = [
        {
            "role": "assistant",
            "content": "Hi! Ask me about **total revenue**, **churn rate**, **top regions**, or **high-risk accounts** in your active dataset.",
        }
    ]


# ==============================================================================
# 3. MODAL DIALOG & ISOLATED LIVE FRAGMENT
# ==============================================================================
@st.dialog("Workspace Data Generator")
def open_data_modal():
    st.write("Generate a fresh synthetic enterprise dataset with custom parameters.")
    rows = st.slider("Number of Records", 100, 5000, 500, step=100)
    seed = st.number_input("Random Seed", 1, 9999, 42)
    if st.button("Generate & Load Dataset", type="primary", width="stretch"):
        st.session_state["active_df"] = generate_enterprise_data(rows=rows, seed=int(seed))
        st.toast(f"Generated {rows:,} records (seed={seed})", icon="✨")
        st.rerun()


@st.fragment(run_every=3)
def live_system_pulse():
    st.subheader("Live System Latency & Throughput Pulse")
    rng = np.random.default_rng()
    pulse_df = pd.DataFrame({
        "API Latency (ms)": rng.normal(42, 6, size=25).round(1),
        "Events / sec": rng.normal(310, 25, size=25).round(0),
    })
    p1, p2 = st.columns([1, 3])
    with p1:
        st.metric("Current P95 Latency", f"{pulse_df['API Latency (ms)'].iloc[-1]} ms")
        st.metric("Live Throughput", f"{int(pulse_df['Events / sec'].iloc[-1])} req/s")
    with p2:
        st.line_chart(pulse_df, height=160)


# ==============================================================================
# 4. GLOBAL SIDEBAR CONTROLS
# ==============================================================================
with st.sidebar:
    st.title("⚡ Nexus Suite")
    st.caption(f"Active Dataset: **{len(st.session_state['active_df']):,} rows**")
    if st.button("Configure Dataset", icon=":material/tune:", width="stretch"):
        open_data_modal()

    st.divider()
    st.subheader("AutoML Hyperparameters")
    n_trees = st.slider("Random Forest Trees", 50, 300, 120, step=10)
    max_depth = st.slider("Max Tree Depth", 2, 15, 6)


# ==============================================================================
# 5. MAIN SINGLE-PAGE TABBED WORKSPACE
# ==============================================================================
st.title("Nexus AI & Data Intelligence Suite")
st.caption("All-in-one executive analytics, live spreadsheet editor, AutoML simulator, and conversational analyst.")

df: pd.DataFrame = st.session_state["active_df"]

tab_dash, tab_studio, tab_ml, tab_chat = st.tabs([
    ":material/monitoring: Executive Dashboard",
    ":material/table_edit: Data Studio & Editor",
    ":material/model_training: AutoML & Simulator",
    ":material/chat: AI Data Analyst",
])

# ------------------------------------------------------------------------------
# TAB 1: EXECUTIVE DASHBOARD
# ------------------------------------------------------------------------------
with tab_dash:
    kpis = compute_kpis(df)
    c1, c2, c3, c4 = st.columns(4, divider=True)
    c1.metric("Total Active MRR", f"${kpis['total_mrr']:,.0f}", "+8.4% MoM")
    c2.metric("Avg Product Usage", f"{kpis['avg_usage']:.1f} / 100", "+2.1 pts")
    c3.metric("Observed Churn Rate", f"{kpis['churn_rate']:.1f}%", "-1.2%", delta_color="inverse")
    c4.metric("MRR at Churn Risk", f"${kpis['at_risk_mrr']:,.0f}", "Needs review", delta_color="off")

    st.divider()
    chart_col1, chart_col2 = st.columns([3, 2])

    with chart_col1:
        st.subheader("MRR Trend by Plan Tier")
        if {"timestamp", "mrr", "plan_tier"}.issubset(df.columns):
            daily = (
                df.assign(date=pd.to_datetime(df["timestamp"]).dt.date)
                .groupby(["date", "plan_tier"], as_index=False)["mrr"]
                .sum()
            )
            fig_area = px.area(
                daily,
                x="date",
                y="mrr",
                color="plan_tier",
                color_discrete_sequence=["#6366F1", "#10B981", "#F59E0B"],
            )
            fig_area.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=340)
            st.plotly_chart(fig_area, width="stretch")

    with chart_col2:
        st.subheader("Usage vs. MRR (Click to Inspect)")
        if {"usage_score", "mrr", "region", "churned"}.issubset(df.columns):
            fig_scatter = px.scatter(
                df,
                x="usage_score",
                y="mrr",
                color="region",
                symbol="churned",
                hover_data=["transaction_id", "plan_tier"],
            )
            fig_scatter.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=340)
            selection = st.plotly_chart(fig_scatter, width="stretch", on_select="rerun", key="dash_scatter")

            points = selection.selection.points if selection else []
            if points:
                st.info(f"Selected {len(points)} data point(s) directly from chart.")

    with st.container(border=True):
        live_system_pulse()

# ------------------------------------------------------------------------------
# TAB 2: DATA STUDIO & LIVE GRID EDITOR
# ------------------------------------------------------------------------------
with tab_studio:
    u_col1, u_col2 = st.columns([3, 1], vertical_alignment="bottom")
    with u_col1:
        uploaded_file = st.file_uploader("Upload a CSV dataset to replace active workspace data", type=["csv"])
    with u_col2:
        if st.button("Reset to Default Dataset", width="stretch"):
            st.session_state["active_df"] = generate_enterprise_data(500)
            st.toast("Workspace reset to default dataset!", icon="🔄")
            st.rerun()

    if uploaded_file is not None:
        try:
            custom_df = pd.read_csv(uploaded_file)
            st.session_state["active_df"] = custom_df
            df = custom_df
            st.success(f"Loaded `{uploaded_file.name}` ({len(custom_df):,} rows, {len(custom_df.columns)} columns).")
        except Exception as exc:
            st.error(f"Could not parse CSV: {exc}")

    with st.expander("Filter & Search Records", expanded=True):
        f1, f2 = st.columns(2)
        search_query = f1.text_input("Search across text columns", placeholder="e.g., Enterprise, APAC, TXN-1004...")
        if "region" in df.columns:
            selected_regions = f2.multiselect("Filter by Region", df["region"].unique(), default=list(df["region"].unique()))
            view_df = df[df["region"].isin(selected_regions)]
        else:
            view_df = df.copy()

        if search_query:
            mask = view_df.astype(str).apply(lambda col: col.str.contains(search_query, case=False, na=False)).any(axis=1)
            view_df = view_df[mask]

    st.subheader(f"Editable Workspace Grid ({len(view_df):,} rows)")
    edited_df = st.data_editor(
        view_df,
        num_rows="dynamic",
        width="stretch",
        height=400,
        column_config={
            "mrr": st.column_config.NumberColumn("MRR ($)", format="$%.2f", min_value=0),
            "usage_score": st.column_config.ProgressColumn("Usage Score", min_value=0, max_value=100, format="%.1f"),
            "churned": st.column_config.CheckboxColumn("Churned?"),
        },
        key="workspace_editor",
    )

    a1, a2, _ = st.columns([1, 1, 2])
    if a1.button("Commit Edits to Session", type="primary", width="stretch"):
        st.session_state["active_df"] = edited_df
        st.toast("Changes saved to active session!", icon="✅")

    csv_bytes = edited_df.to_csv(index=False).encode("utf-8")
    a2.download_button(
        label="Download CSV",
        data=csv_bytes,
        file_name="nexus_export.csv",
        mime="text/csv",
        width="stretch",
    )

# ------------------------------------------------------------------------------
# TAB 3: AUTOML & WHAT-IF CHURN SIMULATOR
# ------------------------------------------------------------------------------
with tab_ml:
    required_cols = {"region", "plan_tier", "mrr", "usage_score", "support_tickets", "nps_score", "churned"}
    ml_df = df if required_cols.issubset(df.columns) else generate_enterprise_data(500)
    if not required_cols.issubset(df.columns):
        st.warning("Custom CSV lacks standard churn columns; using default enterprise dataset for ML Lab.")

    with st.status("Training Random Forest pipeline...", expanded=False) as status:
        model, metrics, importances = train_churn_model(ml_df, n_estimators=n_trees, max_depth=max_depth)
        status.update(label="Model trained and cached!", state="complete")

    m1, m2 = st.columns(2, divider=True)
    m1.metric("Validation Accuracy", f"{metrics['accuracy'] * 100:.1f}%")
    m2.metric("ROC-AUC Score", f"{metrics['roc_auc']:.3f}")

    left, right = st.columns([1, 1], gap="large")
    with left:
        st.subheader("Feature Importance")
        fig_imp = px.bar(
            importances.head(8),
            x="Importance",
            y="Feature",
            orientation="h",
            color="Importance",
            color_continuous_scale="Viridis",
        )
        fig_imp.update_layout(yaxis=dict(autorange="reversed"), margin=dict(l=0, r=0, t=10, b=0), height=360)
        st.plotly_chart(fig_imp, width="stretch")

    with right:
        st.subheader("Real-Time What-If Simulator")
        with st.container(border=True):
            s_region = st.selectbox("Region", ["North America", "Europe", "APAC", "LATAM"])
            s_tier = st.segmented_control("Plan Tier", ["Starter", "Growth", "Enterprise"], default="Enterprise")
            s_mrr = st.number_input("Monthly Recurring Revenue ($)", 100.0, 25000.0, 6500.0, step=250.0)
            s_usage = st.slider("Product Usage Score", 0.0, 100.0, 68.0)
            s_tickets = st.slider("Open Support Tickets", 0, 15, 2)
            s_nps = st.slider("Latest NPS Score", -100, 100, 25)

            sample = pd.DataFrame([{
                "region": s_region,
                "plan_tier": s_tier or "Enterprise",
                "mrr": s_mrr,
                "usage_score": s_usage,
                "support_tickets": s_tickets,
                "nps_score": s_nps,
            }])

            churn_prob = float(model.predict_proba(sample)[0][1])
            st.divider()
            if churn_prob >= 0.5:
                st.error(f"High Churn Risk: **{churn_prob * 100:.1f}%** probability")
            elif churn_prob >= 0.25:
                st.warning(f"Moderate Churn Risk: **{churn_prob * 100:.1f}%** probability")
            else:
                st.success(f"Healthy Account: **{churn_prob * 100:.1f}%** churn probability")

# ------------------------------------------------------------------------------
# TAB 4: CONVERSATIONAL DATA ANALYST
# ------------------------------------------------------------------------------
with tab_chat:
    chat_container = st.container(height=420)
    with chat_container:
        for msg in st.session_state["chat_history"]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    if user_prompt := st.chat_input("Ask a question about your data (e.g., 'What is our total MRR by tier?')..."):
        st.session_state["chat_history"].append({"role": "user", "content": user_prompt})
        with chat_container:
            with st.chat_message("user"):
                st.markdown(user_prompt)

            response = answer_data_question(user_prompt, df)
            st.session_state["chat_history"].append({"role": "assistant", "content": response})
            with st.chat_message("assistant"):
                st.markdown(response)