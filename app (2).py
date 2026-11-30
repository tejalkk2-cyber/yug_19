
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# ==================================================
# PAGE CONFIGURATION
# ==================================================
st.set_page_config(
    page_title="Odisha RERA | Analytics",
    page_icon="🏢",
    layout="wide"
)

# ==================================================
# PROFESSIONAL DESIGN
# ==================================================
st.markdown("""
<style>
.stApp {
    background: #F4F7FB;
}
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
}
.hero {
    background: linear-gradient(120deg, #102A43, #176B87);
    padding: 28px 32px;
    border-radius: 18px;
    color: white;
    margin-bottom: 22px;
}
.hero h1 {
    color: white;
    font-size: 32px;
}
.hero p {
    color: #D9EAF2;
}
.metric-card {
    background: white;
    border: 1px solid #E5ECF3;
    padding: 20px;
    border-radius: 15px;
    box-shadow: 0 4px 14px rgba(20,50,80,0.05);
}
.metric-label {
    color: #64748B;
    font-size: 14px;
}
.metric-value {
    color: #102A43;
    font-size: 28px;
    font-weight: 700;
}
.section-title {
    color: #102A43;
    font-size: 20px;
    font-weight: 700;
    margin-top: 12px;
}
</style>
""", unsafe_allow_html=True)

# ==================================================
# AUTOMATIC EXCEL LOADING
# ==================================================
@st.cache_data
def load_data():

    possible_files = [
        "/content/Odisha_RERA_Cleaned_Data.xlsx",
        "/content/Odisha_RERA_Projects_Extract (1) (3).xlsx",
        "/content/Odisha_RERA_New_Dataset_40_Records_1.xlsx"
    ]

    for file in possible_files:
        if Path(file).exists():
            try:
                data = pd.read_excel(file)

                if not data.empty:
                    return data, Path(file).name

            except Exception as error:
                st.warning(f"Unable to read {Path(file).name}: {error}")

    # Automatic search for another Excel file
    excel_files = list(Path("/content").glob("*.xlsx"))

    for file in excel_files:
        try:
            data = pd.read_excel(file)

            if not data.empty:
                return data, file.name

        except Exception:
            continue

    return None, None


df, source_file = load_data()

# ==================================================
# UPLOAD OPTION
# ==================================================
if df is None:

    st.warning("Excel dataset not found.")

    uploaded_file = st.file_uploader(
        "Upload Odisha RERA Excel Dataset",
        type=["xlsx", "xls"]
    )

    if uploaded_file is not None:
        df = pd.read_excel(uploaded_file)
        source_file = uploaded_file.name

    else:
        st.stop()

# ==================================================
# CLEAN DATA
# ==================================================
df.columns = df.columns.astype(str).str.strip()

text_columns = [
    "District",
    "Project_Status",
    "Project_Type",
    "Promoter_Name"
]

for col in text_columns:

    if col in df.columns:

        df[col] = (
            df[col]
            .fillna("Unknown")
            .astype(str)
            .str.strip()
            .replace("", "Unknown")
        )

if "Total_Units" in df.columns:

    df["Total_Units"] = pd.to_numeric(
        df["Total_Units"],
        errors="coerce"
    ).fillna(0)

if "Proposed_Completion_Date" in df.columns:

    df["Proposed_Completion_Date"] = pd.to_datetime(
        df["Proposed_Completion_Date"],
        errors="coerce"
    )

# ==================================================
# DASHBOARD HEADER
# ==================================================
st.markdown("""
<div class="hero">
    <h1>Odisha RERA Analytics</h1>
    <p>
        Real Estate Project Intelligence |
        District Insights |
        Project Monitoring
    </p>
</div>
""", unsafe_allow_html=True)

st.caption(f"Dataset: {source_file}")

# ==================================================
# SIDEBAR FILTERS
# ==================================================
st.sidebar.title("Dashboard Filters")
st.sidebar.caption("Explore project records")

filtered = df.copy()

filter_columns = [
    "District",
    "Project_Status",
    "Project_Type"
]

for col in filter_columns:

    if col in filtered.columns:

        options = sorted(
            filtered[col].dropna().unique().tolist()
        )

        selected = st.sidebar.multiselect(
            col.replace("_", " "),
            options=options,
            default=options
        )

        filtered = filtered[
            filtered[col].isin(selected)
        ]

# ==================================================
# KPI CALCULATIONS
# ==================================================
total_projects = len(filtered)

district_count = (
    filtered["District"].nunique()
    if "District" in filtered.columns
    else 0
)

promoter_count = (
    filtered["Promoter_Name"].nunique()
    if "Promoter_Name" in filtered.columns
    else 0
)

total_units = (
    filtered["Total_Units"].sum()
    if "Total_Units" in filtered.columns
    else 0
)

# ==================================================
# KPI CARDS
# ==================================================
k1, k2, k3, k4 = st.columns(4)

kpis = [
    ("Total Projects", f"{total_projects:,}"),
    ("Districts", f"{district_count:,}"),
    ("Promoters", f"{promoter_count:,}"),
    ("Total Units", f"{total_units:,.0f}")
]

for column, (label, value) in zip(
    [k1, k2, k3, k4],
    kpis
):

    column.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

st.markdown("---")

# ==================================================
# CHART 1: DISTRICT PROJECT RANKING
# ==================================================
left, right = st.columns([1.4, 1])

with left:

    st.markdown(
        '<div class="section-title">District Project Ranking</div>',
        unsafe_allow_html=True
    )

    if "District" in filtered.columns:

        district_data = (
            filtered["District"]
            .value_counts()
            .head(12)
            .sort_values()
            .reset_index()
        )

        district_data.columns = [
            "District",
            "Projects"
        ]

        fig = px.bar(
            district_data,
            x="Projects",
            y="District",
            orientation="h",
            text="Projects",
            color="Projects",
            color_continuous_scale="Teal"
        )

        fig.update_traces(
            textposition="outside"
        )

        fig.update_layout(
            height=430,
            template="plotly_white",
            coloraxis_showscale=False,
            margin=dict(l=10, r=35, t=20, b=10),
            xaxis_title="Number of Projects",
            yaxis_title=""
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

# ==================================================
# CHART 2: PROJECT STATUS DONUT
# ==================================================
with right:

    st.markdown(
        '<div class="section-title">Project Status Mix</div>',
        unsafe_allow_html=True
    )

    if "Project_Status" in filtered.columns:

        status_data = (
            filtered["Project_Status"]
            .value_counts()
            .reset_index()
        )

        status_data.columns = [
            "Status",
            "Count"
        ]

        fig = px.pie(
            status_data,
            names="Status",
            values="Count",
            hole=0.62,
            color_discrete_sequence=px.colors.qualitative.Safe
        )

        fig.update_traces(
            textinfo="percent",
            textfont_size=13
        )

        fig.update_layout(
            height=430,
            template="plotly_white",
            margin=dict(l=10, r=10, t=20, b=10),
            legend_title=""
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

# ==================================================
# CHART 3: PROJECT TYPE TREEMAP
# ==================================================
st.markdown(
    '<div class="section-title">Project Type Composition</div>',
    unsafe_allow_html=True
)

if "Project_Type" in filtered.columns:

    type_data = (
        filtered["Project_Type"]
        .value_counts()
        .reset_index()
    )

    type_data.columns = [
        "Project Type",
        "Projects"
    ]

    fig = px.treemap(
        type_data,
        path=["Project Type"],
        values="Projects",
        color="Projects",
        color_continuous_scale="Blues"
    )

    fig.update_layout(
        height=390,
        template="plotly_white",
        margin=dict(l=10, r=10, t=20, b=10)
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

# ==================================================
# CHART 4: COMPLETION TIMELINE
# ==================================================
st.markdown(
    '<div class="section-title">Proposed Completion Timeline</div>',
    unsafe_allow_html=True
)

if "Proposed_Completion_Date" in filtered.columns:

    timeline = filtered.dropna(
        subset=["Proposed_Completion_Date"]
    ).copy()

    if not timeline.empty:

        timeline["Completion Year"] = (
            timeline["Proposed_Completion_Date"].dt.year
        )

        year_data = (
            timeline.groupby("Completion Year")
            .size()
            .reset_index(name="Projects")
            .sort_values("Completion Year")
        )

        fig = px.area(
            year_data,
            x="Completion Year",
            y="Projects",
            markers=True,
            color_discrete_sequence=["#176B87"]
        )

        fig.update_layout(
            height=350,
            template="plotly_white",
            xaxis_title="Year",
            yaxis_title="Projects",
            margin=dict(l=10, r=10, t=20, b=10)
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    else:

        st.info("No valid completion dates are available.")

# ==================================================
# PROJECT DATA TABLE
# ==================================================
st.markdown(
    '<div class="section-title">Project Records</div>',
    unsafe_allow_html=True
)

st.dataframe(
    filtered,
    width="stretch",
    height=350,
    hide_index=True
)

# ==================================================
# DOWNLOAD FILTERED DATA
# ==================================================
csv_data = filtered.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    label="Download Filtered Dataset",
    data=csv_data,
    file_name="Odisha_RERA_Filtered_Data.csv",
    mime="text/csv"
)

# ==================================================
# FOOTER
# ==================================================
st.caption(
    "Odisha RERA Analytics | Python • Pandas • Plotly • Streamlit"
)
