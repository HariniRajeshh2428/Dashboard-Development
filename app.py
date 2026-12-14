import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Customer Churn Dashboard", page_icon="📊", layout="wide")

@st.cache_data
def load_data(file):
    data = pd.read_excel(file)
    data["TotalCharges"] = pd.to_numeric(data["TotalCharges"], errors="coerce")
    data["tenure"] = pd.to_numeric(data["tenure"], errors="coerce")
    data["MonthlyCharges"] = pd.to_numeric(data["MonthlyCharges"], errors="coerce")
    data = data.dropna(subset=["Churn", "MonthlyCharges", "tenure"])
    return data

st.title("📊 Customer Churn Analytics Dashboard")
st.caption("Explore customer retention, subscription patterns, and churn drivers.")

with st.sidebar:
    st.header("Dashboard Filters")
    uploaded = st.file_uploader("Upload another Excel dataset (optional)", type=["xlsx"])
    source = uploaded if uploaded is not None else "WA_Fn-UseC_-Telco-Customer-Churn.csv.xlsx"
    df = load_data(source)
    contracts = st.multiselect("Contract type", sorted(df["Contract"].dropna().unique()), default=sorted(df["Contract"].dropna().unique()))
    internet = st.multiselect("Internet service", sorted(df["InternetService"].dropna().unique()), default=sorted(df["InternetService"].dropna().unique()))
    genders = st.multiselect("Gender", sorted(df["gender"].dropna().unique()), default=sorted(df["gender"].dropna().unique()))
    churn_choice = st.multiselect("Churn status", sorted(df["Churn"].dropna().unique()), default=sorted(df["Churn"].dropna().unique()))

filtered = df[
    df["Contract"].isin(contracts) &
    df["InternetService"].isin(internet) &
    df["gender"].isin(genders) &
    df["Churn"].isin(churn_choice)
].copy()

if filtered.empty:
    st.warning("No customers match the selected filters. Please change the filters.")
    st.stop()

total = len(filtered)
churned = int((filtered["Churn"] == "Yes").sum())
rate = churned / total * 100
avg_monthly = filtered["MonthlyCharges"].mean()
avg_tenure = filtered["tenure"].mean()

c1,c2,c3,c4 = st.columns(4)
c1.metric("Customers", f"{total:,}")
c2.metric("Churned Customers", f"{churned:,}")
c3.metric("Churn Rate", f"{rate:.2f}%")
c4.metric("Avg. Monthly Charges", f"${avg_monthly:,.2f}")

st.divider()
left, right = st.columns(2)
with left:
    st.subheader("Churn Distribution")
    churn_counts = filtered["Churn"].value_counts().rename_axis("Churn").reset_index(name="Customers")
    fig = px.pie(churn_counts, names="Churn", values="Customers", hole=0.45,
                 title="Customer retention vs. churn")
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Churn by Contract Type")
    contract_rate = filtered.groupby("Contract", as_index=False).agg(
        Customers=("customerID","count"),
        Churned=("Churn", lambda s: (s == "Yes").sum()))
    contract_rate["Churn Rate (%)"] = contract_rate["Churned"] / contract_rate["Customers"] * 100
    fig = px.bar(contract_rate, x="Contract", y="Churn Rate (%)", color="Contract",
                 hover_data=["Customers","Churned"], title="Churn rate across contract types")
    st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Churn by Payment Method")
    payment = filtered.groupby("PaymentMethod", as_index=False).agg(
        Customers=("customerID","count"),
        Churned=("Churn", lambda s: (s == "Yes").sum()))
    payment["Churn Rate (%)"] = payment["Churned"] / payment["Customers"] * 100
    fig = px.bar(payment, x="PaymentMethod", y="Churn Rate (%)", color="Churn Rate (%)",
                 hover_data=["Customers","Churned"], title="Payment method and churn")
    fig.update_layout(xaxis_tickangle=-25)
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Average Tenure by Churn Status")
    tenure = filtered.groupby("Churn", as_index=False)["tenure"].mean()
    fig = px.bar(tenure, x="Churn", y="tenure", color="Churn",
                 labels={"tenure":"Average tenure (months)"}, title="Average customer tenure")
    st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Monthly Charges by Churn")
    fig = px.box(filtered, x="Churn", y="MonthlyCharges", color="Churn",
                 title="Monthly charge distribution")
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Churn by Internet Service")
    internet_rate = filtered.groupby("InternetService", as_index=False).agg(
        Customers=("customerID","count"),
        Churned=("Churn", lambda s: (s == "Yes").sum()))
    internet_rate["Churn Rate (%)"] = internet_rate["Churned"] / internet_rate["Customers"] * 100
    fig = px.bar(internet_rate, x="InternetService", y="Churn Rate (%)", color="InternetService",
                 hover_data=["Customers","Churned"], title="Churn rate by internet service")
    st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("Customer Data Explorer")
st.dataframe(filtered, use_container_width=True, hide_index=True)
csv = filtered.to_csv(index=False).encode("utf-8")
st.download_button("Download filtered customer data (CSV)", csv, "filtered_customer_churn.csv", "text/csv")

st.subheader("Key Insights & Retention Actions")
full_rate = df.groupby("Contract").apply(lambda x: (x["Churn"] == "Yes").mean()*100, include_groups=False)
highest_contract = full_rate.idxmax()
payment_rates = df.groupby("PaymentMethod").apply(lambda x: (x["Churn"] == "Yes").mean()*100, include_groups=False)
highest_payment = payment_rates.idxmax()
st.markdown(f"""
- **Contract pattern:** {highest_contract} customers show the highest churn rate in the full dataset ({full_rate.max():.1f}%).
- **Payment pattern:** {highest_payment} has the highest churn rate by payment method ({payment_rates.max():.1f}%).
- **Retention action:** Test incentives that encourage longer-term contracts, make automatic payment options easier to adopt, and proactively contact customers showing early signs of disengagement.
- **Service action:** Review support quality and service experience for customer groups with elevated churn.
""")
st.caption("Insights describe associations in this dataset; they do not establish that a factor causes churn.")
