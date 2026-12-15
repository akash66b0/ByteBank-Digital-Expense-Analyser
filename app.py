
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from datetime import date

# Page configuration
st.set_page_config(
    page_title="Byte Bank",
    page_icon="💳",
    layout="wide"
)

# Database connection
conn = sqlite3.connect("bytebank.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL,
    category TEXT NOT NULL,
    amount REAL NOT NULL,
    description TEXT,
    date TEXT NOT NULL
)
""")
conn.commit()


# Add transaction
def add_transaction(t_type, category, amount, description, t_date):
    cursor.execute("""
        INSERT INTO transactions
        (type, category, amount, description, date)
        VALUES (?, ?, ?, ?, ?)
    """, (t_type, category, amount, description, str(t_date)))
    conn.commit()


# Retrieve transactions
def get_transactions():
    return pd.read_sql_query(
        "SELECT * FROM transactions ORDER BY date DESC, id DESC",
        conn
    )


# Delete transaction
def delete_transaction(transaction_id):
    cursor.execute(
        "DELETE FROM transactions WHERE id = ?",
        (transaction_id,)
    )
    conn.commit()


# Custom styling
st.markdown("""
<style>

[data-testid="stMetric"] {
    background-color: #1E293B;
    padding: 22px;
    border-radius: 15px;
    border: 1px solid #334155;
}

[data-testid="stMetricValue"] {
    color: #38BDF8;
    font-weight: 700;
}

[data-testid="stMetricLabel"] {
    color: #F8FAFC;
}

.stButton > button {
    background-color: #0284C7;
    color: white;
    border: none;
    border-radius: 8px;
    font-weight: 600;
}

.stButton > button:hover {
    background-color: #0369A1;
    color: white;
}

</style>
""", unsafe_allow_html=True)

# Sidebar
st.sidebar.title("💳 Byte Bank")
st.sidebar.caption("Digital Expense Analyser")

menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Add Transaction",
        "Transaction History",
        "Expense Analysis",
        "Budget Planner"
    ]
)

df = get_transactions()

income = df[df["type"] == "Income"]["amount"].sum()
expenses = df[df["type"] == "Expense"]["amount"].sum()
balance = income - expenses


# Dashboard
if menu == "Dashboard":

    st.title("💳 Byte Bank")
    st.caption("Track. Analyse. Save.")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Income", f"₹{income:,.2f}")
    col2.metric("Total Expenses", f"₹{expenses:,.2f}")
    col3.metric("Available Balance", f"₹{balance:,.2f}")

    st.divider()

    expense_df = df[df["type"] == "Expense"]

    if not expense_df.empty:

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Expense Distribution")

            category_data = expense_df.groupby(
                "category", as_index=False
            )["amount"].sum()

            fig = px.pie(
                category_data,
                names="category",
                values="amount",
                hole=0.5,
                template="plotly_dark"
            )

            st.plotly_chart(fig, use_container_width=True)

        with col2:
            st.subheader("Income vs Expenses")

            comparison = pd.DataFrame({
                "Type": ["Income", "Expenses"],
                "Amount": [income, expenses]
            })

            fig = px.bar(
                comparison,
                x="Type",
                y="Amount",
                color="Type",
                template="plotly_dark",
                color_discrete_sequence=["#22c55e", "#ef4444"]
            )

            st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("Add expenses to view your financial analysis.")

    st.subheader("Recent Transactions")

    st.dataframe(
        df.head(5),
        use_container_width=True,
        hide_index=True
    )


# Add transaction
elif menu == "Add Transaction":

    st.title("➕ Add Transaction")

    t_type = st.radio(
        "Transaction Type",
        ["Income", "Expense"],
        horizontal=True
    )

    if t_type == "Income":
        categories = [
            "Salary", "Business", "Freelance",
            "Scholarship", "Pocket Money", "Other"
        ]
    else:
        categories = [
            "Food", "Travel", "Shopping",
            "Education", "Health", "Rent",
            "Bills", "Entertainment", "Other"
        ]

    with st.form("transaction_form"):

        category = st.selectbox("Category", categories)

        amount = st.number_input(
            "Amount (₹)",
            min_value=0.01,
            step=1.0
        )

        description = st.text_area("Description")

        t_date = st.date_input(
            "Transaction Date",
            value=date.today()
        )

        submit = st.form_submit_button("Save Transaction")

        if submit:
            add_transaction(
                t_type, category, amount,
                description, t_date
            )
            st.success("Transaction added successfully!")


# Transaction history
elif menu == "Transaction History":

    st.title("📋 Transaction History")

    filter_type = st.selectbox(
        "Filter Transactions",
        ["All", "Income", "Expense"]
    )

    filtered_df = df.copy()

    if filter_type != "All":
        filtered_df = df[df["type"] == filter_type]

    st.dataframe(
        filtered_df,
        use_container_width=True,
        hide_index=True
    )

    csv = filtered_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "Download CSV Report",
        data=csv,
        file_name="bytebank_transactions.csv",
        mime="text/csv"
    )

    st.divider()

    st.subheader("Delete Transaction")

    if not df.empty:

        transaction_id = st.selectbox(
            "Select Transaction ID",
            df["id"].tolist()
        )

        if st.button("Delete Transaction"):
            delete_transaction(transaction_id)
            st.rerun()

    else:
        st.info("No transactions available.")


# Expense analysis
elif menu == "Expense Analysis":

    st.title("📊 Expense Analysis")

    expense_df = df[df["type"] == "Expense"].copy()

    if not expense_df.empty:

        expense_df["date"] = pd.to_datetime(expense_df["date"])

        expense_df["Month"] = (
            expense_df["date"].dt.to_period("M").astype(str)
        )

        monthly = expense_df.groupby(
            "Month", as_index=False
        )["amount"].sum()

        st.subheader("Monthly Spending Trend")

        fig = px.line(
            monthly,
            x="Month",
            y="amount",
            markers=True,
            template="plotly_dark"
        )

        st.plotly_chart(fig, use_container_width=True)

        category_data = expense_df.groupby(
            "category", as_index=False
        )["amount"].sum()

        st.subheader("Category-wise Expenses")

        fig = px.bar(
            category_data,
            x="category",
            y="amount",
            color="category",
            template="plotly_dark"
        )

        st.plotly_chart(fig, use_container_width=True)

        highest = category_data.loc[
            category_data["amount"].idxmax()
        ]

        st.warning(
            f"Highest spending category: {highest['category']} "
            f"— ₹{highest['amount']:,.2f}"
        )

        if income > 0:
            savings_rate = ((income - expenses) / income) * 100

            st.metric(
                "Savings Rate",
                f"{savings_rate:.2f}%"
            )

    else:
        st.info("No expense data available.")


# Budget planner
elif menu == "Budget Planner":

    st.title("🎯 Monthly Budget Planner")

    budget = st.number_input(
        "Set Monthly Budget (₹)",
        min_value=1.0,
        value=5000.0,
        step=500.0
    )

    current_month = date.today().strftime("%Y-%m")

    monthly_expenses = df[
        (df["type"] == "Expense") &
        (df["date"].str.startswith(current_month))
    ]["amount"].sum()

    remaining = budget - monthly_expenses
    usage = monthly_expenses / budget

    col1, col2, col3 = st.columns(3)

    col1.metric("Monthly Budget", f"₹{budget:,.2f}")
    col2.metric("Amount Spent", f"₹{monthly_expenses:,.2f}")
    col3.metric("Remaining Budget", f"₹{remaining:,.2f}")

    st.progress(min(float(usage), 1.0))

    st.write(f"Budget Utilised: {usage * 100:.2f}%")

    if usage >= 1:
        st.error("⚠️ You have reached or exceeded your monthly budget!")

    elif usage >= 0.8:
        st.warning("You have used at least 80% of your budget.")

    else:
        st.success("Your spending is within the budget.")

    st.subheader("Financial Tip")

    st.info(
        "Track unnecessary expenses and try to save "
        "a portion of your monthly income."
    )


# Footer
st.sidebar.divider()
st.sidebar.caption("Byte Bank | Digital Expense Analyser")
