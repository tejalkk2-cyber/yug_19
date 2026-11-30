
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import glob
import os

# =========================================================
# PAGE CONFIG
# =========================================================
st.set_page_config(
    page_title="Odisha RERA | 3D Analytics",
    page_icon="🏢",
    layout="wide"
)

# =========================================================
# PROFESSIONAL DESIGN
# =========================================================
st.markdown("""
<style>
.stApp {
    background: #F3F6FB;
}
.hero {
    background: linear-gradient(120deg,#102A43,#176B87);
    padding: 28px;
    border-radius: 18px;
    color: white;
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
    padding: 20px;
    border-radius: 15px;
    border: 1px solid #E5ECF3;
}
.metric-label {
    color: #64748B;
    font-size: 14px;
}
.metric-value {
    color: #102A43;
    font-size: 28px;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)

# =========================================================
# AUTOMATIC EXCEL LOADING + OPTIONAL MANUAL UPLOAD
# =========================================================
# Auto-searches Google Drive and Colab folders. Mount Drive in Colab
# if the workbook is stored in Google Drive.
EXCEL_FOLDERS = [
    "/content/drive/MyDrive/RERA_Data",
    "/content/drive/MyDrive",
    "/content",
]

@st.cache_data
def load_excel_file(file_path, modified_time, file_size):
    data = pd.read_excel(file_path)
    data.columns = (
        data.columns.astype(str)
        .str.strip()
        .str.replace(" ", "_", regex=False)
    )
    return data, os.path.basename(file_path)


def find_excel_files():
    found = []
    for folder in EXCEL_FOLDERS:
        found.extend(glob.glob(os.path.join(folder, "*.xlsx")))
    # Ignore Excel temporary/lock files and remove duplicate paths.
    found = list(dict.fromkeys(
        f for f in found if not os.path.basename(f).startswith("~$")
    ))
    return found


st.sidebar.markdown("### Excel Data Source")
uploaded_excel = st.sidebar.file_uploader(
    "Upload Excel file (optional)",
    type=["xlsx"],
    help="If you upload a workbook, it will be used for this dashboard session. Otherwise, the app loads Excel automatically from Google Drive or /content."
)

if uploaded_excel is not None:
    df = pd.read_excel(uploaded_excel)
    df.columns = (
        df.columns.astype(str)
        .str.strip()
        .str.replace(" ", "_", regex=False)
    )
    source_file = uploaded_excel.name
    st.sidebar.success("Using uploaded Excel file")
else:
    excel_files = find_excel_files()
    preferred_files = [
        f for f in excel_files
        if "RERA_Cleaned_Data" in os.path.basename(f)
    ]
    candidates = preferred_files if preferred_files else excel_files

    if candidates:
        excel_file = max(candidates, key=os.path.getmtime)
        df, source_file = load_excel_file(
            excel_file,
            os.path.getmtime(excel_file),
            os.path.getsize(excel_file)
        )
        st.sidebar.success("Excel loaded automatically")
    else:
        st.warning(
            "No Excel workbook found automatically. Upload your Odisha RERA .xlsx file in the sidebar, "
            "or save it in /content/drive/MyDrive/RERA_Data."
        )
        st.stop()

# =========================================================
# FIND COLUMNS AUTOMATICALLY
# =========================================================
def find_col(names):

    for name in names:
        if name in df.columns:
            return name

    for col in df.columns:
        for name in names:
            if name.lower() in col.lower():
                return col

    return None


district = find_col([
    "District", "District_Name",
    "Locality_City", "City"
])

status = find_col([
    "Project_Status", "Status",
    "RERA_Status"
])

ptype = find_col([
    "Project_Type", "Property_Type",
    "Type"
])

promoter = find_col([
    "Promoter_Name", "Promoter",
    "Developer_Name"
])

units = find_col([
    "Total_Units", "Units",
    "Total_Unit", "Number_of_Units"
])

completion = find_col([
    "Proposed_Completion_Date",
    "Completion_Date",
    "Project_Completion_Date"
])

# =========================================================
# CLEAN DATA
# =========================================================
for col in [district, status, ptype, promoter]:

    if col:
        df[col] = (
            df[col]
            .fillna("Unknown")
            .astype(str)
            .str.strip()
            .replace("", "Unknown")
        )

if units:
    df[units] = pd.to_numeric(
        df[units], errors="coerce"
    ).fillna(0)

if completion:
    df[completion] = pd.to_datetime(
        df[completion], errors="coerce"
    )

# =========================================================
# HEADER
# =========================================================
st.markdown("""
<div class="hero">
    <h1>Odisha RERA 3D Analytics</h1>
    <p>Real Estate Project Intelligence • District Monitoring • Project Insights</p>
</div>
""", unsafe_allow_html=True)

st.caption(f"Automatically loaded Excel: {source_file}")

# =========================================================
# SIDEBAR FILTERS
# =========================================================
st.sidebar.title("Dashboard Filters")

filtered = df.copy()

for col in [district, status, ptype]:

    if col:

        options = sorted(
            filtered[col].dropna().unique().tolist()
        )

        selected = st.sidebar.multiselect(
            col.replace("_", " "),
            options,
            default=options
        )

        filtered = filtered[
            filtered[col].isin(selected)
        ]

# =========================================================
# KPI CARDS
# =========================================================
k1, k2, k3, k4 = st.columns(4)

kpis = [
    ("Total Projects", len(filtered)),
    ("Districts", filtered[district].nunique() if district else 0),
    ("Promoters", filtered[promoter].nunique() if promoter else 0),
    ("Total Units", filtered[units].sum() if units else 0)
]

for col, (label, value) in zip(
    [k1, k2, k3, k4], kpis
):

    col.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value:,.0f}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

st.markdown("---")

# =========================================================
# 3D GEOMETRY FUNCTIONS
# =========================================================
def add_mesh(fig, vertices, faces, color, label):

    x, y, z = zip(*vertices)

    fig.add_trace(
        go.Mesh3d(
            x=x,
            y=y,
            z=z,
            i=[f[0] for f in faces],
            j=[f[1] for f in faces],
            k=[f[2] for f in faces],
            color=color,
            opacity=0.95,
            flatshading=True,
            hovertext=[label] * len(x),
            hoverinfo="text",
            showscale=False
        )
    )


def cuboid(fig, x, y, z0, z1, color, label,
           width=0.65, depth=0.65):

    x0, x1 = x-width/2, x+width/2
    y0, y1 = y-depth/2, y+depth/2

    vertices = [
        (x0,y0,z0), (x1,y0,z0),
        (x1,y1,z0), (x0,y1,z0),
        (x0,y0,z1), (x1,y0,z1),
        (x1,y1,z1), (x0,y1,z1)
    ]

    faces = [
        (0,1,2),(0,2,3),
        (4,5,6),(4,6,7),
        (0,1,5),(0,5,4),
        (1,2,6),(1,6,5),
        (2,3,7),(2,7,6),
        (3,0,4),(3,4,7)
    ]

    add_mesh(fig, vertices, faces, color, label)


def cylinder(fig, x, y, z0, z1, color, label,
             radius=0.30, sides=20):

    angles = np.linspace(
        0, 2*np.pi, sides, endpoint=False
    )

    vertices = []

    for z in [z0, z1]:
        for angle in angles:
            vertices.append((
                x + radius*np.cos(angle),
                y + radius*np.sin(angle),
                z
            ))

    faces = []

    for i in range(sides):

        j = (i+1) % sides

        faces.append((i, j, sides+j))
        faces.append((i, sides+j, sides+i))

    add_mesh(fig, vertices, faces, color, label)


def cone(fig, x, y, z0, z1, color, label,
         radius=0.35, sides=20):

    angles = np.linspace(
        0, 2*np.pi, sides, endpoint=False
    )

    vertices = [
        (
            x + radius*np.cos(a),
            y + radius*np.sin(a),
            z0
        )
        for a in angles
    ]

    vertices.append((x, y, z1))

    faces = []

    for i in range(sides):
        j = (i+1) % sides
        faces.append((i, j, sides))

    add_mesh(fig, vertices, faces, color, label)


def pyramid(fig, x, y, z0, z1, color, label):

    w = 0.35

    vertices = [
        (x-w,y-w,z0),
        (x+w,y-w,z0),
        (x+w,y+w,z0),
        (x-w,y+w,z0),
        (x,y,z1)
    ]

    faces = [
        (0,1,4),(1,2,4),
        (2,3,4),(3,0,4)
    ]

    add_mesh(fig, vertices, faces, color, label)


def prism(fig, x, y, z0, z1, color, label):

    w = 0.35

    vertices = [
        (x-w,y,z0),
        (x+w,y,z0),
        (x,y+w,z0),
        (x-w,y,z1),
        (x+w,y,z1),
        (x,y+w,z1)
    ]

    faces = [
        (0,1,2),(3,4,5),
        (0,1,4),(0,4,3),
        (1,2,5),(1,5,4),
        (2,0,3),(2,3,5)
    ]

    add_mesh(fig, vertices, faces, color, label)

# =========================================================
# 3D CHART LAYOUT
# =========================================================
def create_chart(title, xlabels, ylabels, ztitle):

    fig = go.Figure()

    fig.update_layout(
        title=dict(text=title, x=0.5),
        template="plotly_white",
        height=600,
        margin=dict(l=10,r=10,t=65,b=10),
        scene=dict(
            xaxis=dict(
                title="Category",
                tickmode="array",
                tickvals=list(range(len(xlabels))),
                ticktext=xlabels
            ),
            yaxis=dict(
                title="Group",
                tickmode="array",
                tickvals=list(range(len(ylabels))),
                ticktext=ylabels
            ),
            zaxis=dict(
                title=ztitle,
                rangemode="tozero"
            ),
            camera=dict(
                eye=dict(x=1.7,y=1.7,z=1.3)
            ),
            aspectratio=dict(
                x=1.4,y=1.1,z=0.8
            )
        )
    )

    return fig


def display_chart(fig):

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# =========================================================
# DISTRICT COUNTS
# =========================================================
if district:

    district_counts = (
        filtered[district]
        .value_counts()
        .head(10)
        .reset_index()
    )

    district_counts.columns = [
        "District", "Count"
    ]

else:

    district_counts = pd.DataFrame({
        "District": ["All Projects"],
        "Count": [len(filtered)]
    })

district_names = district_counts["District"].tolist()

# =========================================================
# CHART 1 - 3D BAR
# =========================================================
st.subheader("Chart 1 | 3D Bar Chart")

fig = create_chart(
    "District Project Ranking",
    district_names,
    ["Projects"],
    "Project Count"
)

for i, row in district_counts.iterrows():

    cuboid(
        fig, i, 0, 0, row["Count"],
        "#2563EB",
        f"{row['District']} | Projects: {row['Count']}"
    )

display_chart(fig)

# =========================================================
# CHART 2 - 3D STACKED BAR
# =========================================================
st.subheader("Chart 2 | 3D Stacked Bar")

if district and status:

    stack = (
        filtered.groupby([district, status])
        .size()
        .reset_index(name="Count")
    )

    stack = stack[
        stack[district].isin(district_names)
    ]

    status_names = stack[status].unique().tolist()

    fig = create_chart(
        "District Project Status",
        district_names,
        status_names,
        "Projects"
    )

    colors = [
        "#2563EB","#0D9488","#F59E0B",
        "#9333EA","#DB2777","#64748B"
    ]

    for xi, d in enumerate(district_names):

        base = 0

        for yi, s in enumerate(status_names):

            value = stack[
                (stack[district] == d) &
                (stack[status] == s)
            ]["Count"].sum()

            if value > 0:

                cuboid(
                    fig, xi, yi, base, base+value,
                    colors[yi % len(colors)],
                    f"{d} | {s} | {value}"
                )

                base += value

    display_chart(fig)

# =========================================================
# CHART 3 - 3D WATERFALL
# =========================================================
st.subheader("Chart 3 | 3D Waterfall")

fig = create_chart(
    "Cumulative District Projects",
    district_names,
    ["Change"],
    "Cumulative Projects"
)

cumulative = 0

for i, row in district_counts.iterrows():

    value = row["Count"]

    cuboid(
        fig, i, 0, cumulative,
        cumulative+value,
        "#0D9488",
        f"{row['District']} | Added: {value}"
    )

    cumulative += value

display_chart(fig)

# =========================================================
# CHART 4 - 3D FLOATING BAR
# =========================================================
st.subheader("Chart 4 | 3D Floating Bar")

fig = create_chart(
    "District Project Range",
    district_names,
    ["Floating"],
    "Project Count"
)

for i, row in district_counts.iterrows():

    low = row["Count"] * 0.35
    high = row["Count"]

    cuboid(
        fig, i, 0, low, high,
        "#EA580C",
        f"{row['District']} | Range: {low:.0f}-{high:.0f}"
    )

display_chart(fig)

# =========================================================
# CHART 5 - 3D RADIAL BAR
# =========================================================
st.subheader("Chart 5 | 3D Radial Bar")

fig = go.Figure()

for i, row in district_counts.iterrows():

    angle = 2*np.pi*i/max(len(district_counts),1)

    x = 3*np.cos(angle)
    y = 3*np.sin(angle)

    cylinder(
        fig, x, y, 0, row["Count"],
        "#7C3AED",
        f"{row['District']} | {row['Count']}"
    )

fig.update_layout(
    title="Radial District Project Distribution",
    template="plotly_white",
    height=600,
    scene=dict(
        xaxis_title="Radial X",
        yaxis_title="Radial Y",
        zaxis_title="Projects",
        camera=dict(eye=dict(x=1.5,y=1.5,z=1.5))
    )
)

display_chart(fig)

# =========================================================
# CHART 6 - 3D HISTOGRAM
# =========================================================
st.subheader("Chart 6 | 3D Histogram")

if units:

    unit_values = filtered[units].clip(lower=0)

    bins = pd.cut(
        unit_values,
        bins=8,
        duplicates="drop"
    )

    hist = bins.value_counts().sort_index()

    fig = create_chart(
        "Project Unit Distribution",
        [str(x) for x in hist.index],
        ["Frequency"],
        "Project Frequency"
    )

    for i, (interval, count) in enumerate(hist.items()):

        cuboid(
            fig, i, 0, 0, count,
            "#0891B2",
            f"{interval} | Frequency: {count}"
        )

    display_chart(fig)

# =========================================================
# CHART 7 - 3D BLOCK MATRIX
# =========================================================
st.subheader("Chart 7 | 3D Block Matrix")

if district and ptype:

    matrix = (
        filtered.groupby([district, ptype])
        .size()
        .reset_index(name="Count")
    )

    matrix = matrix[
        matrix[district].isin(district_names)
    ]

    types = matrix[ptype].unique().tolist()

    fig = create_chart(
        "District and Project Type Matrix",
        district_names,
        types,
        "Projects"
    )

    for _, row in matrix.iterrows():

        xi = district_names.index(row[district])
        yi = types.index(row[ptype])

        cuboid(
            fig, xi, yi, 0, row["Count"],
            "#D97706",
            f"{row[district]} | {row[ptype]} | {row['Count']}"
        )

    display_chart(fig)

# =========================================================
# CHART 8 - 3D PRISM
# =========================================================
st.subheader("Chart 8 | 3D Prism Chart")

fig = create_chart(
    "District Project Prism",
    district_names,
    ["Projects"],
    "Project Count"
)

for i, row in district_counts.iterrows():

    prism(
        fig, i, 0, 0, row["Count"],
        "#059669",
        f"{row['District']} | {row['Count']}"
    )

display_chart(fig)

# =========================================================
# CHART 9 - 3D PYRAMID
# =========================================================
st.subheader("Chart 9 | 3D Pyramid Chart")

fig = create_chart(
    "District Project Pyramid",
    district_names,
    ["Projects"],
    "Project Count"
)

for i, row in district_counts.iterrows():

    pyramid(
        fig, i, 0, 0, row["Count"],
        "#9333EA",
        f"{row['District']} | {row['Count']}"
    )

display_chart(fig)

# =========================================================
# CHART 10 - 3D FUNNEL
# =========================================================
st.subheader("Chart 10 | 3D Funnel")

fig = go.Figure()

sorted_counts = district_counts.sort_values(
    "Count", ascending=False
).reset_index(drop=True)

for i, row in sorted_counts.iterrows():

    radius = max(row["Count"],1) / max(
        sorted_counts["Count"].max(),1
    )

    cone(
        fig, 0, 0, i, i+1,
        "#DB2777",
        f"{row['District']} | {row['Count']}",
        radius=radius
    )

fig.update_layout(
    title="District Project Funnel",
    template="plotly_white",
    height=600,
    scene=dict(
        xaxis_title="X",
        yaxis_title="Y",
        zaxis_title="District Rank"
    )
)

display_chart(fig)

# =========================================================
# CHART 11 - 3D CYLINDER
# =========================================================
st.subheader("Chart 11 | 3D Cylinder")

fig = create_chart(
    "District Project Cylinders",
    district_names,
    ["Projects"],
    "Project Count"
)

for i, row in district_counts.iterrows():

    cylinder(
        fig, i, 0, 0, row["Count"],
        "#0891B2",
        f"{row['District']} | {row['Count']}"
    )

display_chart(fig)

# =========================================================
# CHART 12 - 3D CONE
# =========================================================
st.subheader("Chart 12 | 3D Cone")

fig = create_chart(
    "District Project Cones",
    district_names,
    ["Projects"],
    "Project Count"
)

for i, row in district_counts.iterrows():

    cone(
        fig, i, 0, 0, row["Count"],
        "#F59E0B",
        f"{row['District']} | {row['Count']}"
    )

display_chart(fig)

# =========================================================
# PROJECT DATA TABLE
# =========================================================
st.subheader("Project Records")

st.dataframe(
    filtered,
    use_container_width=True,
    hide_index=True
)

# =========================================================
# DOWNLOAD
# =========================================================
csv_data = filtered.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    "Download Filtered Excel Data as CSV",
    data=csv_data,
    file_name="Odisha_RERA_Filtered_Data.csv",
    mime="text/csv"
)

st.caption(
    "Odisha RERA 3D Analytics | Python • Pandas • Plotly • Streamlit"
)
