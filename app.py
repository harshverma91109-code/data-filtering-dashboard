import streamlit as st
import pandas as pd
import plotly.express as px

from data_utils import (
    load_multiple_files,
    clean_dataframe,
    apply_filter
)

from analytics import (
    create_pivot,
    generate_auto_charts,
    create_forecast
)

from reports import (
    create_excel,
    create_pdf,
    create_powerpoint
)


# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------

st.set_page_config(
    page_title="AI Data Analytics Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Advanced Data Analytics Dashboard")

st.caption(
    "Upload • Merge • Clean • Search • Filter • "
    "Pivot • Forecast • Visualize • Export"
)


# --------------------------------------------------
# MULTIPLE FILE UPLOAD
# --------------------------------------------------

st.sidebar.header("📂 Upload Your Data")

uploaded_files = st.sidebar.file_uploader(
    "Upload CSV, Excel or JSON files",
    type=["csv", "xlsx", "json"],
    accept_multiple_files=True,
    key="multiple_file_upload"
)

merge_type = st.sidebar.selectbox(
    "Choose File Merge Method",
    ["Append Rows", "Join Two Files"]
)

if not uploaded_files:
    st.info(
        "Upload one or more CSV, Excel or JSON files "
        "from the sidebar to start."
    )

    st.markdown("""
    ### Dashboard Features

    - Multiple file upload and merge
    - Automatic data cleaning
    - Global search
    - Multiple column filters
    - Advanced filter builder
    - KPI summary
    - Custom multi-graph dashboard
    - Automatic charts
    - Cross-filtering between charts
    - Pivot table generator
    - Forecasting and predictions
    - CSV, Excel, PDF and PowerPoint reports
    """)

    st.stop()


# --------------------------------------------------
# LOAD FILES
# --------------------------------------------------

try:
    # File names and sizes form a simple upload signature.
    upload_signature = tuple(
        (file.name, file.size)
        for file in uploaded_files
    ) + (merge_type,)

    if (
        "loaded_signature" not in st.session_state
        or st.session_state.loaded_signature != upload_signature
    ):
        source_df = load_multiple_files(
            uploaded_files,
            merge_type
        )

        st.session_state.source_df = source_df.copy()
        st.session_state.loaded_signature = upload_signature

    source_df = st.session_state.source_df.copy()

except Exception as e:
    st.error(f"File loading error: {e}")
    st.stop()


if source_df.empty or len(source_df.columns) == 0:
    st.warning("Your uploaded files contain no data.")
    st.stop()


st.success(
    f"Successfully loaded {len(uploaded_files)} file(s)!"
)


# --------------------------------------------------
# AUTOMATIC DATA CLEANING
# --------------------------------------------------

st.header("🧹 Automatic Data Cleaning")

with st.expander("Open Data Cleaning Options", expanded=False):

    clean_col1, clean_col2 = st.columns(2)

    with clean_col1:
        remove_duplicates = st.checkbox(
            "Remove Duplicate Rows",
            value=True
        )

        remove_empty = st.checkbox(
            "Remove Completely Empty Rows / Columns",
            value=True
        )

    with clean_col2:
        fill_missing = st.checkbox(
            "Fill Missing Values (Median / Mode)",
            value=False
        )

        standardize_names = st.checkbox(
            "Standardize Column Names",
            value=True
        )

    cleaned_df = clean_dataframe(
        source_df,
        remove_duplicates=remove_duplicates,
        remove_empty=remove_empty,
        fill_missing=fill_missing,
        standardize_names=standardize_names
    )

    st.write("Original Data Shape:", source_df.shape)
    st.write("Cleaned Data Shape:", cleaned_df.shape)

    st.write(
        "Missing values before cleaning:",
        int(source_df.isna().sum().sum())
    )

    st.write(
        "Missing values after cleaning:",
        int(cleaned_df.isna().sum().sum())
    )

    use_cleaned_data = st.checkbox(
        "Use cleaned data for dashboard",
        value=True
    )

if use_cleaned_data:
    original_df = cleaned_df.copy()
else:
    original_df = source_df.copy()


if original_df.empty or len(original_df.columns) == 0:
    st.warning("No data is available after cleaning.")
    st.stop()


# --------------------------------------------------
# GLOBAL SEARCH
# --------------------------------------------------

st.header("🔎 Search Data")

search = st.text_input(
    "Search across all columns",
    placeholder="Search Delhi, Sales, IT..."
)

df = original_df.copy()

if search:
    mask = df.astype(str).apply(
        lambda col: col.str.contains(
            search,
            case=False,
            na=False,
            regex=False
        )
    ).any(axis=1)

    df = df[mask]


# --------------------------------------------------
# EXISTING MULTI-COLUMN FILTERS
# --------------------------------------------------

st.header("🎯 Advanced Multi-Column Filters")

filter_columns = st.multiselect(
    "Select columns you want to filter",
    options=list(original_df.columns),
    key="existing_filter_columns"
)

for col in filter_columns:

    st.markdown(f"**Filter: {col}**")

    if pd.api.types.is_numeric_dtype(original_df[col]):

        numeric_data = original_df[col].dropna()

        if numeric_data.empty:
            continue

        minimum = float(numeric_data.min())
        maximum = float(numeric_data.max())

        if minimum == maximum:
            df = df[df[col] == minimum]

            st.caption(f"Value: {minimum}")

        else:
            selected_range = st.slider(
                f"Choose range for {col}",
                min_value=minimum,
                max_value=maximum,
                value=(minimum, maximum),
                key=f"filter_{col}"
            )

            df = df[
                df[col].between(
                    selected_range[0],
                    selected_range[1]
                )
            ]

    else:
        options = sorted(
            original_df[col]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        selected_values = st.multiselect(
            f"Choose values for {col}",
            options=options,
            key=f"values_{col}"
        )

        if selected_values:
            df = df[
                df[col].astype(str).isin(selected_values)
            ]


# --------------------------------------------------
# ADVANCED FILTER BUILDER
# --------------------------------------------------

st.header("⚙️ Advanced Filter Builder")

with st.expander("Create Custom Filter", expanded=False):

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:
        advanced_column = st.selectbox(
            "Choose Column",
            options=list(original_df.columns),
            key="advanced_filter_column"
        )

    with filter_col2:
        operator = st.selectbox(
            "Choose Condition",
            [
                "Equals",
                "Not Equals",
                "Contains",
                "Greater Than",
                "Less Than",
                "Is Empty",
                "Is Not Empty"
            ],
            key="advanced_filter_operator"
        )

    filter_value = None

    if operator not in ["Is Empty", "Is Not Empty"]:

        if operator in ["Greater Than", "Less Than"]:
            filter_value = st.number_input(
                "Enter Numeric Value",
                value=0.0,
                key="advanced_numeric_value"
            )
        else:
            filter_value = st.text_input(
                "Enter Filter Value",
                key="advanced_text_value"
            )

    if st.button(
        "Apply Advanced Filter",
        key="apply_advanced_filter"
    ):
        try:
            df = apply_filter(
                df,
                advanced_column,
                operator,
                filter_value
            )

            st.session_state.advanced_filter_applied = True

        except Exception as e:
            st.error(f"Filter error: {e}")


if st.button("🔄 Reset All Filters"):
    st.rerun()


# --------------------------------------------------
# KPI CARDS
# --------------------------------------------------

st.header("📈 Data Summary")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Records",
    len(original_df)
)

c2.metric(
    "Filtered Records",
    len(df)
)

c3.metric(
    "Total Columns",
    len(original_df.columns)
)

c4.metric(
    "Missing Values",
    int(df.isna().sum().sum())
)


if df.empty:
    st.warning("No records match your filters.")
    st.stop()


# --------------------------------------------------
# COLUMN SELECTION
# --------------------------------------------------

st.header("📋 Select Columns")

selected_columns = st.multiselect(
    "Choose columns to display",
    options=list(df.columns),
    default=list(df.columns),
    key="display_columns"
)

if not selected_columns:
    st.warning("Please select at least one column.")
    st.stop()


# --------------------------------------------------
# ROW SELECTION AND DATA DISPLAY
# --------------------------------------------------

st.header("🔢 Select Number of Rows")

row_limit = st.slider(
    "How many rows do you want to display?",
    min_value=1,
    max_value=len(df),
    value=min(100, len(df)),
    key="row_limit"
)

display_df = df[selected_columns].head(row_limit)

st.caption(
    f"Displaying {len(display_df)} rows "
    f"out of {len(df)} filtered rows."
)

st.dataframe(
    display_df,
    use_container_width=True,
    height=400
)


# --------------------------------------------------
# AUTOMATIC DASHBOARD GENERATOR
# --------------------------------------------------

st.header("✨ Automatic Dashboard Generator")

if not df.empty:

    try:
        auto_charts = generate_auto_charts(df)

        if auto_charts:
            for chart_index, fig in enumerate(auto_charts):
                st.plotly_chart(
                    fig,
                    use_container_width=True,
                    key=f"auto_chart_{chart_index}"
                )
        else:
            st.info(
                "Not enough suitable columns "
                "to generate automatic charts."
            )

    except Exception as e:
        st.warning(f"Automatic chart error: {e}")


# --------------------------------------------------
# CUSTOM MULTI-GRAPH DASHBOARD
# --------------------------------------------------

st.header("📊 Custom Multi-Graph Dashboard")

numeric_columns = df.select_dtypes(
    include="number"
).columns.tolist()

all_columns = list(df.columns)

if numeric_columns:

    number_of_charts = st.number_input(
        "How many graphs do you want?",
        min_value=1,
        max_value=12,
        value=4,
        step=1,
        key="number_of_charts"
    )

    layout_columns = st.selectbox(
        "Choose Dashboard Layout",
        [1, 2, 3],
        index=1,
        format_func=lambda x: f"{x} Column(s)",
        key="layout_columns"
    )

    chart_types = [
        "Bar Chart",
        "Line Chart",
        "Area Chart",
        "Pie Chart",
        "Doughnut Chart",
        "Scatter Plot",
        "Histogram",
        "Box Plot",
        "Violin Plot"
    ]

    for i in range(int(number_of_charts)):

        if i % layout_columns == 0:
            chart_columns = st.columns(layout_columns)

        with chart_columns[i % layout_columns]:

            st.subheader(f"📈 Graph {i + 1}")

            chart_type = st.selectbox(
                "Graph Type",
                chart_types,
                key=f"chart_type_{i}"
            )

            y_axis = st.selectbox(
                "Y Axis",
                numeric_columns,
                key=f"y_axis_{i}"
            )

            if chart_type == "Histogram":

                fig = px.histogram(
                    df,
                    x=y_axis,
                    title=f"Distribution of {y_axis}"
                )

            else:

                x_axis = st.selectbox(
                    "X Axis / Category",
                    all_columns,
                    key=f"x_axis_{i}"
                )

                if chart_type == "Bar Chart":
                    fig = px.bar(df, x=x_axis, y=y_axis)

                elif chart_type == "Line Chart":
                    fig = px.line(df, x=x_axis, y=y_axis)

                elif chart_type == "Area Chart":
                    fig = px.area(df, x=x_axis, y=y_axis)

                elif chart_type == "Pie Chart":
                    fig = px.pie(
                        df,
                        names=x_axis,
                        values=y_axis
                    )

                elif chart_type == "Doughnut Chart":
                    fig = px.pie(
                        df,
                        names=x_axis,
                        values=y_axis,
                        hole=0.5
                    )

                elif chart_type == "Scatter Plot":
                    fig = px.scatter(
                        df,
                        x=x_axis,
                        y=y_axis
                    )

                elif chart_type == "Box Plot":
                    fig = px.box(
                        df,
                        x=x_axis,
                        y=y_axis
                    )

                elif chart_type == "Violin Plot":
                    fig = px.violin(
                        df,
                        x=x_axis,
                        y=y_axis,
                        box=True
                    )

            # UNIQUE KEY PREVENTS DUPLICATE CHART ID ERROR
            st.plotly_chart(
                fig,
                use_container_width=True,
                key=f"custom_graph_{i}"
            )

else:
    st.info(
        "Please upload a dataset with numeric columns "
        "to create graphs."
    )


# --------------------------------------------------
# CROSS-FILTERING BETWEEN GRAPHS
# --------------------------------------------------

st.header("🔗 Cross-Filtering Between Graphs")

if len(numeric_columns) >= 2:

    cross_col1, cross_col2 = st.columns(2)

    with cross_col1:
        cross_x = st.selectbox(
            "Select X Axis",
            numeric_columns,
            key="cross_filter_x"
        )

    with cross_col2:
        cross_y = st.selectbox(
            "Select Y Axis",
            numeric_columns,
            index=1,
            key="cross_filter_y"
        )

    cross_df = df.reset_index(drop=True).copy()

    cross_fig = px.scatter(
        cross_df,
        x=cross_x,
        y=cross_y,
        title="Select points, box or lasso to filter data"
    )

    event = st.plotly_chart(
        cross_fig,
        key="cross_filter_scatter",
        on_select="rerun",
        selection_mode=["points", "box", "lasso"],
        use_container_width=True
    )

    selected_indices = []

    try:
        selected_indices = (
            event.selection.point_indices
        )
    except Exception:
        selected_indices = []

    if selected_indices:

        selected_df = cross_df.iloc[
            selected_indices
        ].copy()

        st.success(
            f"{len(selected_df)} data points selected."
        )

        st.subheader("Selected Data")

        st.dataframe(
            selected_df,
            use_container_width=True
        )

        if len(numeric_columns) >= 1:

            st.subheader("Selected Data Analysis")

            selected_fig = px.histogram(
                selected_df,
                x=cross_y,
                title=f"Selected {cross_y} Distribution"
            )

            st.plotly_chart(
                selected_fig,
                key="cross_filter_histogram",
                use_container_width=True
            )

            category_columns = [
                col for col in selected_df.columns
                if not pd.api.types.is_numeric_dtype(
                    selected_df[col]
                )
            ]

            if category_columns:
                category = category_columns[0]

                summary = (
                    selected_df.groupby(
                        category,
                        dropna=False
                    )[cross_y]
                    .sum()
                    .reset_index()
                    .head(20)
                )

                selected_bar = px.bar(
                    summary,
                    x=category,
                    y=cross_y,
                    title="Selected Data Category Summary"
                )

                st.plotly_chart(
                    selected_bar,
                    key="cross_filter_bar",
                    use_container_width=True
                )

    else:
        st.info(
            "Select points on the scatter graph "
            "to see filtered charts and records."
        )

else:
    st.info(
        "Cross-filtering requires at least two numeric columns."
    )


# --------------------------------------------------
# PIVOT TABLE GENERATOR
# --------------------------------------------------

st.header("📑 Pivot Table Generator")

if numeric_columns:

    pivot_col1, pivot_col2 = st.columns(2)

    with pivot_col1:
        index_column = st.selectbox(
            "Select Rows / Index",
            all_columns,
            key="pivot_index"
        )

        value_column = st.selectbox(
            "Select Values",
            numeric_columns,
            key="pivot_value"
        )

    with pivot_col2:
        aggregation = st.selectbox(
            "Aggregation",
            ["sum", "mean", "count", "min", "max", "median"],
            key="pivot_aggregation"
        )

        optional_columns = [
            "None"
        ] + [
            col for col in all_columns
            if col != index_column
        ]

        columns_choice = st.selectbox(
            "Select Columns (Optional)",
            optional_columns,
            key="pivot_columns"
        )

    if st.button("Generate Pivot Table"):

        try:
            columns_col = (
                None
                if columns_choice == "None"
                else columns_choice
            )

            pivot_df = create_pivot(
                df,
                index_column,
                value_column,
                aggregation,
                columns_col
            )

            st.session_state.pivot_result = pivot_df

        except Exception as e:
            st.error(f"Pivot table error: {e}")

    if "pivot_result" in st.session_state:

        st.subheader("Pivot Table Result")

        st.dataframe(
            st.session_state.pivot_result,
            use_container_width=True
        )

        pivot_csv = st.session_state.pivot_result.to_csv(
            index=False
        ).encode("utf-8-sig")

        st.download_button(
            "Download Pivot Table CSV",
            data=pivot_csv,
            file_name="pivot_table.csv",
            mime="text/csv",
            key="download_pivot"
        )

else:
    st.info(
        "Pivot table requires at least one numeric column."
    )


# --------------------------------------------------
# FORECASTING AND PREDICTIONS
# --------------------------------------------------

st.header("🔮 Forecasting & Predictions")

date_candidates = []

for col in df.columns:

    if not pd.api.types.is_numeric_dtype(df[col]):

        converted = pd.to_datetime(
            df[col],
            errors="coerce"
        )

        if converted.notna().sum() >= 5:
            date_candidates.append(col)


if date_candidates and numeric_columns:

    forecast_col1, forecast_col2 = st.columns(2)

    with forecast_col1:
        date_column = st.selectbox(
            "Select Date Column",
            date_candidates,
            key="forecast_date"
        )

    with forecast_col2:
        value_column = st.selectbox(
            "Select Numeric Column",
            numeric_columns,
            key="forecast_value"
        )

    forecast_periods = st.slider(
        "How many future periods?",
        min_value=1,
        max_value=30,
        value=7,
        key="forecast_periods"
    )

    if st.button("Generate Forecast"):

        try:
            history, forecast = create_forecast(
                df,
                date_column,
                value_column,
                forecast_periods
            )

            st.session_state.forecast_history = history
            st.session_state.forecast_result = forecast

        except Exception as e:
            st.error(f"Forecast error: {e}")

    if "forecast_result" in st.session_state:

        history = st.session_state.forecast_history
        forecast = st.session_state.forecast_result

        st.subheader("Forecast Results")

        st.dataframe(
            forecast,
            use_container_width=True
        )

        history_plot = history.copy()
        history_plot["Type"] = "Actual"
        history_plot = history_plot.rename(
            columns={"Actual": "Value"}
        )

        forecast_plot = forecast.copy()
        forecast_plot["Type"] = "Forecast"
        forecast_plot = forecast_plot.rename(
            columns={"Predicted": "Value"}
        )

        combined_forecast = pd.concat(
            [history_plot, forecast_plot],
            ignore_index=True
        )

        forecast_fig = px.line(
            combined_forecast,
            x="Date",
            y="Value",
            color="Type",
            title="Actual vs Forecast"
        )

        st.plotly_chart(
            forecast_fig,
            key="forecast_chart",
            use_container_width=True
        )

else:
    st.info(
        "Forecasting needs a date column with at least "
        "5 valid dates and one numeric column."
    )


# --------------------------------------------------
# EXPORT: CSV + EXCEL + PDF + POWERPOINT
# --------------------------------------------------

st.header("⬇️ Export Data & Reports")

export_df = df[selected_columns].copy()

csv_data = export_df.to_csv(
    index=False
).encode("utf-8-sig")

excel_data = create_excel(export_df)
pdf_data = create_pdf(export_df)
ppt_data = create_powerpoint(export_df)

download_col1, download_col2 = st.columns(2)

with download_col1:

    st.download_button(
        "📄 Download CSV",
        data=csv_data,
        file_name="filtered_data.csv",
        mime="text/csv",
        key="download_csv"
    )

    st.download_button(
        "📊 Download Excel",
        data=excel_data,
        file_name="analytics_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key="download_excel"
    )

with download_col2:

    st.download_button(
        "📕 Download PDF",
        data=pdf_data,
        file_name="analytics_report.pdf",
        mime="application/pdf",
        key="download_pdf"
    )

    st.download_button(
        "📽️ Download PowerPoint",
        data=ppt_data,
        file_name="analytics_report.pptx",
        mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        key="download_powerpoint"
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "AI Data Analytics Dashboard | "
    "Upload • Clean • Analyze • Visualize • Forecast • Export"
)
