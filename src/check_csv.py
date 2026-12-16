import os
import pandas as pd


def check_csv(file_path, output_folder, library="pandas"):


    # load the file
    data = pd.read_csv(file_path)

    # whole file results
    file_facts = {
        "file_size_mb": os.path.getsize(file_path) / 1e6,
        "memory_mb": data.memory_usage(deep=True).sum() / 1e6,
        "rows": len(data),
        "columns": len(data.columns),
        "duplicate_rows": data.duplicated().sum(),
    }

    # one row table, so it can be saved as a CSV
    file_summary = pd.DataFrame([file_facts])


    column_rows = []

    for column in data.columns:

        values = data[column]

        row = {}
        row["column"] = column
        row["type"] = str(values.dtype)
        row["nans"] = values.isna().sum()
        row["unique_values"] = values.nunique()

        # Numeric columns fill first with .is_numeric_dtype() check
        # Text columns get NaN there instead, so the numbers stay as numbers when the summary is read back in
        # Text columns put their alphabetical first/last value in separate
        # columns (for YYYY-MM-DD dates this is the date range).
        if pd.api.types.is_numeric_dtype(values):
            row["min"] = values.min()
            row["max"] = values.max()
            row["range"] = values.max() - values.min()
            row["mean"] = values.mean()
            row["median"] = values.median()
            row["std"] = values.std()
            row["text_first"] = float("nan")
            row["text_last"] = float("nan")
        else:
            row["min"] = float("nan")
            row["max"] = float("nan")
            row["range"] = float("nan")
            row["mean"] = float("nan")
            row["median"] = float("nan")
            row["std"] = float("nan")
            row["text_first"] = values.min()
            row["text_last"] = values.max()

        column_rows.append(row)

    column_summary = pd.DataFrame(column_rows)


 
    column_summary = column_summary.set_index("column")

    # print results in terminal
    print("File:", file_path)
    print(file_summary.to_string(index=False))
    print(column_summary.to_string())

    # save smmary csv's
    os.makedirs(output_folder, exist_ok=True)

    # names the outputs after the input file
    base_name = os.path.splitext(os.path.basename(file_path))[0]
    file_summary_path = os.path.join(output_folder, base_name + "_file_summary.csv")
    column_summary_path = os.path.join(output_folder, base_name + "_column_summary.csv")

    # writes empty cells as nan
    file_summary.to_csv(file_summary_path, index=False, na_rep="NaN")
    column_summary.to_csv(column_summary_path, na_rep="NaN")

    print()
    print("Saved:", file_summary_path)
    print("Saved:", column_summary_path)

    return data, file_summary, column_summary

