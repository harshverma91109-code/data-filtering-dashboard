import pandas as pd
import numpy as np
from statsmodels.tsa.holtwinters import ExponentialSmoothing


def create_pivot(
    df,
    index_col,
    value_col,
    aggregation="sum",
    columns_col=None
):
    """Create a pivot table."""

    allowed = ["sum", "mean", "count", "min", "max", "median"]

    if aggregation not in allowed:
        raise ValueError("Invalid aggregation.")

    if aggregation == "count":
        values = df.pivot_table(
            index=index_col,
            columns=columns_col,
            values=value_col,
            aggfunc="count",
            fill_value=0
        )
    else:
        values = df.pivot_table(
            index=index_col,
            columns=columns_col,
            values=value_col,
            aggfunc=aggregation,
            fill_value=0
        )

    return values.reset_index()


def generate_auto_charts(df):
    """Generate automatic charts based on available columns."""

    import plotly.express as px

    charts = []

    numeric_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    categorical_columns = df.select_dtypes(
        exclude="number"
    ).columns.tolist()

    for col in numeric_columns[:3]:
        fig = px.histogram(
            df,
            x=col,
            title=f"Distribution of {col}"
        )
        charts.append(fig)

    if numeric_columns and categorical_columns:
        category = categorical_columns[0]
        value = numeric_columns[0]

        summary = (
            df.groupby(category, dropna=False)[value]
            .sum()
            .reset_index()
            .head(20)
        )

        fig = px.bar(
            summary,
            x=category,
            y=value,
            title=f"{value} by {category}"
        )

        charts.append(fig)

    if len(numeric_columns) >= 2:
        corr = df[numeric_columns].corr(numeric_only=True)

        fig = px.imshow(
            corr,
            text_auto=True,
            title="Correlation Heatmap"
        )

        charts.append(fig)

    return charts


def create_forecast(df, date_col, value_col, periods=7):
    """Create a simple Holt trend forecast."""

    data = df[[date_col, value_col]].copy()

    data[date_col] = pd.to_datetime(
        data[date_col],
        errors="coerce"
    )

    data[value_col] = pd.to_numeric(
        data[value_col],
        errors="coerce"
    )

    data = data.dropna()

    data = (
        data.groupby(date_col)[value_col]
        .mean()
        .sort_index()
    )

    if len(data) < 5:
        raise ValueError(
            "Forecasting requires at least 5 valid date records."
        )

    model = ExponentialSmoothing(
        data,
        trend="add",
        seasonal=None,
        initialization_method="estimated"
    )

    fitted_model = model.fit(optimized=True)

    forecast_values = fitted_model.forecast(periods)

    # Infer frequency where possible.
    frequency = pd.infer_freq(data.index)

    if frequency:
        future_dates = pd.date_range(
            start=data.index[-1],
            periods=periods + 1,
            freq=frequency
        )[1:]
    else:
        median_gap = data.index.to_series().diff().median()

        if pd.isna(median_gap):
            median_gap = pd.Timedelta(days=1)

        future_dates = [
            data.index[-1] + median_gap * i
            for i in range(1, periods + 1)
        ]

    history = pd.DataFrame({
        "Date": data.index,
        "Actual": data.values
    })

    forecast = pd.DataFrame({
        "Date": future_dates,
        "Predicted": np.asarray(forecast_values)
    })

    return history, forecast
