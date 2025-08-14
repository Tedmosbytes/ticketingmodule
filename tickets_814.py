import streamlit as st
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import io

st.set_page_config(page_title="Ticket Dashboard", layout="wide")

# Sidebar Navigation
page = st.sidebar.radio("📍 Navigate", ["📊 Dashboard", "📈 Charts"])

st.title("🎫 Ticket Details Interactive Dashboard")

uploaded_file = st.file_uploader("📁 Upload your Excel file", type=["xlsx"])

if uploaded_file:
    df = pd.read_excel(uploaded_file)
    df = df.loc[:, ~df.columns.str.contains('^Unnamed')]

    # User selects date column
    date_column = st.selectbox("📆 Select the 'Created Date' column:", df.columns)
    try:
        df[date_column] = pd.to_datetime(df[date_column], errors='coerce')
        df = df.dropna(subset=[date_column])
        df['Date'] = df[date_column].dt.date
        df['Hour'] = df[date_column].dt.hour

        # 📆 Date range filter
        min_date, max_date = df['Date'].min(), df['Date'].max()
        date_range = st.sidebar.date_input("📅 Filter by Date Range", value=(min_date, max_date))
        if isinstance(date_range, tuple):
            start_date, end_date = date_range
            df = df[(df['Date'] >= start_date) & (df['Date'] <= end_date)]

        # Sidebar filters
        campuses = st.sidebar.multiselect("🎓 Filter by Campus", df['Campus'].unique(), default=df['Campus'].unique())
        categories = st.sidebar.multiselect("📂 Filter by Category", df['Category'].unique(), default=df['Category'].unique())
        tutors = st.sidebar.multiselect("👨‍🏫 Filter by Tutor", df['Tutors'].unique(), default=df['Tutors'].unique())

        df_filtered = df[
            (df['Campus'].isin(campuses)) &
            (df['Category'].isin(categories)) &
            (df['Tutors'].isin(tutors))
        ]

        # ---------- DASHBOARD PAGE ----------
        if page == "📊 Dashboard":
            st.markdown(f"### Showing {len(df_filtered)} tickets")
            st.markdown("## 📊 Summary Tables")

            # --- Campus Daily Summary Table ---
            st.markdown("### 🗂️ Campus Daily Ticket Summary")
            campus_order = sorted(df_filtered['Campus'].unique())
            campus_summary = (
                df_filtered
                .groupby(['Campus', 'Date'])
                .size()
                .unstack(fill_value=0)
            )
            campus_summary = campus_summary.reindex(campus_order)
            campus_summary['Total'] = campus_summary.sum(axis=1)
            total_row_campus = pd.DataFrame(campus_summary.sum(axis=0)).T
            total_row_campus.index = ['Total']
            campus_summary = pd.concat([campus_summary, total_row_campus])

            campus_summary_formatted = campus_summary.applymap(lambda x: f"{int(x):,}" if isinstance(x, (int, float)) else x)
            st.table(campus_summary_formatted)

            # Download Campus Summary
            buffer = io.BytesIO()
            campus_summary.to_excel(buffer, index=True, sheet_name='Campus Summary')
            buffer.seek(0)
            st.download_button(
                label="📁 Download Campus Summary as Excel",
                data=buffer,
                file_name="campus_summary.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            # --- Tutor Summary Table ---
            st.markdown("### 👨‍🏫 Tutor Summary")
            tutor_counts = df_filtered['Tutors'].value_counts().reset_index()
            tutor_counts.columns = ['Tutor', 'Tickets']
            tutor_counts['% of Total'] = (tutor_counts['Tickets'] / tutor_counts['Tickets'].sum() * 100).round(2)
            tutor_counts.index = range(1, len(tutor_counts) + 1)  # numeric legend reference
            total_row_tutor = pd.DataFrame([['Total', tutor_counts['Tickets'].sum(), 100.0]], columns=tutor_counts.columns)
            tutor_counts = pd.concat([tutor_counts, total_row_tutor], ignore_index=True)

            tutor_counts_formatted = tutor_counts.copy()
            tutor_counts_formatted['Tickets'] = tutor_counts_formatted['Tickets'].apply(lambda x: f"{int(x):,}")
            tutor_counts_formatted['% of Total'] = tutor_counts_formatted['% of Total'].apply(lambda x: f"{x:.2f}%")
            st.table(tutor_counts_formatted)

            # --- Ticket Categories Summary Table ---
            st.markdown("### 📂 Ticket Categories Summary")
            category_counts = df_filtered['Category'].value_counts().reset_index()
            category_counts.columns = ['Category', 'Tickets']
            category_counts['% of Total'] = (category_counts['Tickets'] / category_counts['Tickets'].sum() * 100).round(2)
            total_row_category = pd.DataFrame([['Total', category_counts['Tickets'].sum(), 100.0]], columns=category_counts.columns)
            category_counts = pd.concat([category_counts, total_row_category], ignore_index=True)

            category_counts_formatted = category_counts.copy()
            category_counts_formatted['Tickets'] = category_counts_formatted['Tickets'].apply(lambda x: f"{int(x):,}")
            category_counts_formatted['% of Total'] = category_counts_formatted['% of Total'].apply(lambda x: f"{x:.2f}%")
            st.table(category_counts_formatted)

        # ---------- CHARTS PAGE ----------
        elif page == "📈 Charts":
            st.markdown("### 📊 All Charts")

            def bar_chart(data, title, xlabel, ylabel):
                fig, ax = plt.subplots(figsize=(6, 4))
                sns.barplot(x=data.index, y=data.values, ax=ax)
                ax.set_title(title)
                ax.set_xlabel(xlabel)
                ax.set_ylabel(ylabel)
                plt.xticks(rotation=45)
                st.pyplot(fig)

            colA, colB = st.columns(2)
            with colA:
                bar_chart(df_filtered['Campus'].value_counts(), "Tickets by Campus", "Campus", "Count")
            with colB:
                bar_chart(df_filtered['Category'].value_counts(), "Tickets by Category", "Category", "Count")

            colC, colD = st.columns(2)
            with colC:
                tickets_by_date = df_filtered.groupby('Date').size()
                fig, ax = plt.subplots(figsize=(6, 4))
                tickets_by_date.plot(kind='line', marker='o', ax=ax)
                ax.set_title("Tickets Over Time")
                ax.set_xlabel("Date")
                ax.set_ylabel("Count")
                plt.xticks(rotation=45)
                st.pyplot(fig)
            with colD:
                bar_chart(df_filtered['Hour'].value_counts().sort_index(), "Tickets by Hour", "Hour", "Count")

            # Tutor chart with numeric legend
            tutor_counts_chart = df_filtered['Tutors'].value_counts().reset_index()
            tutor_counts_chart.columns = ['Tutor', 'Tickets']
            tutor_counts_chart.index = range(1, len(tutor_counts_chart) + 1)

            fig, ax = plt.subplots(figsize=(8, 5))
            sns.barplot(x=tutor_counts_chart.index, y=tutor_counts_chart['Tickets'], ax=ax)
            ax.set_title("Tickets by Tutor")
            ax.set_xlabel("Tutor #")
            ax.set_ylabel("Ticket Count")

            legend_labels = [f"{i} - {name}" for i, name in zip(tutor_counts_chart.index, tutor_counts_chart['Tutor'])]
            handles = [plt.Line2D([0], [0], color='black', lw=2) for _ in legend_labels]
            ax.legend(handles, legend_labels, title="Legend (Tutor)", loc="upper right", bbox_to_anchor=(1.3, 1))

            st.pyplot(fig)

    except Exception as e:
        st.error(f"❌ Error: {e}")
else:
    st.info("👆 Upload an Excel file to get started.")
