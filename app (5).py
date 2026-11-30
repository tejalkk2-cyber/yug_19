
import streamlit as st
import pandas as pd
import plotly.express as px
import os
import glob
from pathlib import Path

# ==================================================
# PAGE CONFIG
# ==================================================
st.set_page_config(
    page_title="Odisha RERA Analytics",
    page_icon="🏢",
    layout="wide"
)

st.title("🏢 Odisha RERA Analytics Dashboard")
st.caption("Interactive Real Estate Project Analytics")

# ==================================================
# EXCEL FILE LOCATIONS
# ==================================================
APP_FOLDER = Path("/content")

try:
    APP_FOLDER = Path(__file__).resolve().parent
except NameError:
    pass

DATA_FOLDER = APP_FOLDER / "data"

# Google Drive folder for Colab
DRIVE_FOLDER = Path("/content/drive/MyDrive/RERA_Data")

# ==================================================
# FIND EXCEL FILE AUTOMATICALLY
# ==================================================
def find_excel_files():

    locations = [
        DATA_FOLDER,
        APP_FOLDER,
        DRIVE_FOLDER
    ]

    files = []

    for folder in locations:
        if folder.exists():
            files.extend(folder.glob("*.xlsx"))

    # Remove Excel temporary files
    files = [
        f for f in files
        if not f.name.startswith("~$")
    ]

    # Remove duplicates
    files = list(set(files))

    return files


@st.cache_data
def load_excel(file_path, modified_time):

    data = pd.read_excel(file_path)

    data.columns = (
        data.columns.astype(str)
        .str.strip()
        .str.replace(" ", "_", regex=False)
    )

    return data


# ==================================================
# SIDEBAR
# ==================================================
st.sidebar.header("📂 Excel Data")

uploaded_file = st.sidebar.file_uploader(
    "Upload Odisha RERA Excel",
    type=["xlsx"]
)

# ==================================================
# LOAD DATA
# ==================================================
if uploaded_file is not None:

    df = pd.read_excel(uploaded_file)
    source_name = uploaded_file.name

else:

    excel_files = find_excel_files()

    if not excel_files:

        st.error("Excel workbook not found automatically.")

        st.info(
            "Place your Excel file in the data folder "
            "or Google Drive RERA_Data folder."
        )

        st.stop()

    # Select latest Excel file
    excel_file = max(
        excel_files,
        key=lambda file: file.stat().st_mtime
    )

    df = load_excel(
        str(excel_file),
        excel_file.stat().st_mtime
    )

    source_name = excel_file.name


# ==================================================
# CLEAN DATA
# ==================================================
df.columns = (
    df.columns.astype(str)
    .str.strip()
    .str.replace(" ", "_", regex=False)
)

for column in df.select_dtypes(include="object").columns:
    df[column] = df[column].astype("string").str.strip()

st.success(f"Excel loaded successfully: {source_name}")

# ==================================================
# SIDEBAR FILTERS
# ==================================================
filtered_df = df.copy()

filter_columns = [
    "District",
    "Project_Status",
    "Project_Type"
]

for column in filter_columns:

    if column in filtered_df.columns:

        options = sorted(
            filtered_df[column]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        selected = st.sidebar.multiselect(
            column.replace("_", " "),
            options,
            default=options
        )

        if selected:
            filtered_df = filtered_df[
                filtered_df[column].astype(str).isin(selected)
            ]

# ==================================================
# KPI CARDS
# ==================================================
st.subheader("📊 Key Performance Indicators")

k1, k2, k3, k4 = st.columns(4)

k1.metric(
    "Total Projects",
    f"{len(filtered_df):,}"
)

if "District" in filtered_df.columns:
    k2.metric(
        "Total Districts",
        filtered_df["District"].nunique()
    )
else:
    k2.metric("Total Districts", "N/A")

if "Promoter_Name" in filtered_df.columns:
    k3.metric(
        "Total Promoters",
        filtered_df["Promoter_Name"].nunique()
    )
else:
    k3.metric("Total Promoters", "N/A")

unit_column = next(
    (
        column for column in
        ["Total_Units", "Total_Unit", "Units"]
        if column in filtered_df.columns
    ),
    None
)

if unit_column:
    total_units = pd.to_numeric(
        filtered_df[unit_column],
        errors="coerce"
    ).fillna(0).sum()

    k4.metric("Total Units", f"{total_units:,.0f}")
else:
    k4.metric("Total Units", "N/A")

# ==================================================
# CHARTS
# ==================================================
st.subheader("📈 Project Analytics")

chart1, chart2 = st.columns(2)

if "District" in filtered_df.columns:

    district_data = (
        filtered_df["District"]
        .astype(str)
        .value_counts()
        .reset_index()
    )

    district_data.columns = ["District", "Projects"]

    chart1.plotly_chart(
        px.bar(
            district_data.head(15),
            x="District",
            y="Projects",
            title="Projects by District",
            color="Projects"
        ),
        use_container_width=True
    )

elif "Project_Status" in filtered_df.columns:

    status_data = (
        filtered_df["Project_Status"]
        .astype(str)
        .value_counts()
        .reset_index()
    )

    status_data.columns = ["Status", "Projects"]

    chart1.plotly_chart(
        px.bar(
            status_data,
            x="Status",
            y="Projects",
            title="Projects by Status"
        ),
        use_container_width=True
    )

else:
    chart1.info("District or Project_Status column not found.")

if "Project_Status" in filtered_df.columns:

    status_data = (
        filtered_df["Project_Status"]
        .astype(str)
        .value_counts()
        .reset_index()
    )

    status_data.columns = ["Status", "Projects"]

    chart2.plotly_chart(
        px.pie(
            status_data,
            names="Status",
            values="Projects",
            title="Project Status Distribution",
            hole=0.45
        ),
        use_container_width=True
    )

elif "Project_Type" in filtered_df.columns:

    type_data = (
        filtered_df["Project_Type"]
        .astype(str)
        .value_counts()
        .reset_index()
    )

    type_data.columns = ["Project Type", "Projects"]

    chart2.plotly_chart(
        px.bar(
            type_data,
            x="Project Type",
            y="Projects",
            title="Projects by Type"
        ),
        use_container_width=True
    )

else:
    chart2.info("Project_Status or Project_Type column not found.")

# ==================================================
# DATA TABLE
# ==================================================
st.subheader("📋 Odisha RERA Project Records")

st.dataframe(
    filtered_df,
    use_container_width=True,
    hide_index=True
)

# ==================================================
# DOWNLOAD
# ==================================================
st.download_button(
    label="⬇️ Download Filtered Data",
    data=filtered_df.to_csv(index=False).encode("utf-8"),
    file_name="Odisha_RERA_Filtered_Data.csv",
    mime="text/csv"
)
