import pandas as pd
import streamlit as st


st.set_page_config(page_title="DataFrame Compare", layout="wide")
st.title("DataFrame Compare")
st.write("Upload two CSV files and highlight row-level differences.")


def read_csv(upload, sep):
    if upload is None:
        return None
    try:
        return pd.read_csv(upload, sep=sep)
    except Exception as exc:
        st.error(f"Failed to read CSV: {exc}")
        return None


def align_frames(left_df, right_df, keys):
    if keys:
        left_base = left_df.set_index(keys, drop=False)
        right_base = right_df.set_index(keys, drop=False)
    else:
        left_base = left_df.copy()
        right_base = right_df.copy()

    left_index = left_base.index
    right_index = right_base.index

    left_aligned, right_aligned = left_base.align(right_base, join="outer", axis=0)

    in_left = left_aligned.index.isin(left_index)
    in_right = left_aligned.index.isin(right_index)

    diff_mask = (left_aligned != right_aligned) & ~(
        left_aligned.isna() & right_aligned.isna()
    )
    row_diff = diff_mask.any(axis=1)

    status = pd.Series("same", index=left_aligned.index)
    status[in_left & ~in_right] = "only_left"
    status[~in_left & in_right] = "only_right"
    status[in_left & in_right & row_diff] = "different"

    return left_aligned, right_aligned, status


def build_display(left_aligned, right_aligned, status):
    left_display = left_aligned.add_suffix(" (left)")
    right_display = right_aligned.add_suffix(" (right)")
    combined = pd.concat([left_display, right_display], axis=1)
    combined.insert(0, "status", status)
    return combined


def style_rows(df):
    colors = {
        "different": "background-color: #fff3bf;",
        "only_left": "background-color: #e7f5ff;",
        "only_right": "background-color: #ffe8cc;",
        "same": "",
    }

    def row_style(row):
        return [colors.get(row["status"], "")] * len(row)

    return df.style.apply(row_style, axis=1)


with st.sidebar:
    st.header("Inputs")
    sep = st.text_input("CSV delimiter", value=",")
    left_upload = st.file_uploader("Left CSV", type=["csv"])
    right_upload = st.file_uploader("Right CSV", type=["csv"])

left_df = read_csv(left_upload, sep)
right_df = read_csv(right_upload, sep)

if left_df is not None and right_df is not None:
    st.subheader("Preview")
    st.write("Left", left_df.head())
    st.write("Right", right_df.head())

    common_columns = [c for c in left_df.columns if c in right_df.columns]
    keys = st.multiselect(
        "Key columns (optional). If empty, row index is used.",
        options=common_columns,
    )

    left_aligned, right_aligned, status = align_frames(left_df, right_df, keys)
    combined = build_display(left_aligned, right_aligned, status)

    st.subheader("Summary")
    counts = status.value_counts().reindex(
        ["different", "only_left", "only_right", "same"], fill_value=0
    )
    st.write(counts.to_frame("rows"))

    st.subheader("Differences")
    filter_status = st.multiselect(
        "Show rows with status",
        options=["different", "only_left", "only_right", "same"],
        default=["different", "only_left", "only_right"],
    )
    filtered = combined[combined["status"].isin(filter_status)]
    st.dataframe(style_rows(filtered), use_container_width=True)
else:
    st.info("Upload two CSV files to compare.")
