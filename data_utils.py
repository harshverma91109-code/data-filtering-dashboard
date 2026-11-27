import pandas as pd
import numpy as np


def read_uploaded_file(file):
    """Read CSV, Excel or JSON uploaded file."""
    file.seek(0)
    name = file.name.lower()

    if name.endswith(".csv"):
        return pd.read_csv(file)

    elif name.endswith(".xlsx"):
        return pd.read_excel(file)

    elif name.endswith(".json"):
        return pd.read_json(file)

    else:
        raise ValueError(f"Unsupported file: {file.name}")


def load_multiple_files(files, merge_type="Append Rows"):
    """Load multiple files and append or join them."""

    frames = []

    for file in files:
        temp = read_uploaded_file(file)
        temp["Source_File"] = file.name
        frames.append(temp)

    if not frames:
        raise ValueError("Please upload at least one file.")

    if merge_type == "Append Rows":
        result = pd.concat(frames, ignore_index=True, sort=False)

    elif merge_type == "Join Two Files":
        if len(frames) != 2:
            raise ValueError("Join mode requires exactly two files.")

        left, right = frames

        common_columns = [
            col for col in left.columns
            if col in right.columns and col != "Source_File"
        ]

        if not common_columns:
            raise ValueError(
                "No common column found for joining the files."
            )

        join_column = common_columns[0]

        result = pd.merge(
            left,
            right,
            on=join_column,
            how="inner",
            suffixes=("_left", "_right")
        )

    else:
        raise ValueError("Invalid merge type.")

    return result


def clean_dataframe(
    df,
    remove_duplicates=True,
    remove_empty=True,
    fill_missing=False,
    standardize_names=True
):
    """Clean a copy of the dataframe."""

    cleaned = df.copy()

    if remove_empty:
        cleaned = cleaned.dropna(how="all")
        cleaned = cleaned.dropna(axis=1, how="all")

    if remove_duplicates:
        cleaned = cleaned.drop_duplicates()

    if standardize_names:
        cleaned.columns = [
            str(col).strip().lower().replace(" ", "_")
            for col in cleaned.columns
        ]

    # Convert numeric-looking text columns to numbers.
    for col in cleaned.columns:
        if cleaned[col].dtype == "object":
            converted = pd.to_numeric(
                cleaned[col],
                errors="coerce"
            )

            if converted.notna().sum() > 0:
                original_count = cleaned[col].notna().sum()

                if converted.notna().sum() / max(original_count, 1) >= 0.8:
                    cleaned[col] = converted

    if fill_missing:
        for col in cleaned.columns:

            if pd.api.types.is_numeric_dtype(cleaned[col]):
                median_value = cleaned[col].median()

                if pd.notna(median_value):
                    cleaned[col] = cleaned[col].fillna(median_value)

            else:
                mode_values = cleaned[col].mode(dropna=True)

                if not mode_values.empty:
                    cleaned[col] = cleaned[col].fillna(
                        mode_values.iloc[0]
                    )

    return cleaned


def apply_filter(df, column, operator, value=None):
    """Apply one advanced filter condition."""

    series = df[column]

    if operator == "Equals":
        return df[series.astype(str) == str(value)]

    elif operator == "Not Equals":
        return df[series.astype(str) != str(value)]

    elif operator == "Contains":
        return df[
            series.astype(str).str.contains(
                str(value),
                case=False,
                na=False,
                regex=False
            )
        ]

    elif operator == "Greater Than":
        numeric = pd.to_numeric(series, errors="coerce")
        return df[numeric > float(value)]

    elif operator == "Less Than":
        numeric = pd.to_numeric(series, errors="coerce")
        return df[numeric < float(value)]

    elif operator == "Is Empty":
        return df[series.isna() | (series.astype(str).str.strip() == "")]

    elif operator == "Is Not Empty":
        return df[series.notna() & (series.astype(str).str.strip() != "")]

    return df
