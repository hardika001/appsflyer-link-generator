import streamlit as st
import pandas as pd
from link_generator import (
    load_reference, available_campaigns, available_link_types,
    get_campaign_parameters, generate_batch
)

st.set_page_config(page_title="AppsFlyer Link Generator", page_icon="🔗", layout="wide")
st.title("🔗 AppsFlyer Link Generator")
st.caption("Version 1.0 · Campaign templates and parameter rules are read from your reference sheet.")

default_file = "data/AF Link Reference Sheet.xlsx"
uploaded_reference = st.sidebar.file_uploader("Upload updated reference workbook", type=["xlsx"])
source = uploaded_reference if uploaded_reference else default_file

try:
    samples, rules = load_reference(source)
except Exception as exc:
    st.error(f"Could not read reference workbook: {exc}")
    st.stop()

st.sidebar.success("Reference sheet loaded")
st.sidebar.caption("Upload a newer .xlsx whenever you update the reference. Live Google Sheets sync will be added in the next integration step.")

campaign = st.selectbox("Campaign", available_campaigns(samples))
link_types = available_link_types(samples, campaign)
link_type = st.selectbox("Link Type", link_types)

os_options = ["AOS", "IOS", "Both"]
if link_type.strip().casefold() == "onelink":
    # Your current reference workbook stores the OneLink template with OS = Both.
    os_options = ["Both"]
os_choice = st.selectbox("OS", os_options, help="Both + Normal generates separate AOS and IOS links. OneLink uses its single template.")

st.subheader("PID input")
pid_mode = st.radio("PID method", ["Enter PID(s) manually", "Select publisher(s) from mapping"], horizontal=True)

pids = []
if pid_mode == "Enter PID(s) manually":
    raw_pids = st.text_area("Enter one PID per line", placeholder="publisher1_int\npublisher2_int")
    pids = [x.strip() for x in raw_pids.splitlines() if x.strip()]
else:
    if "Publisher Mapping" not in pd.ExcelFile(source).sheet_names:
        st.info("Your current workbook does not yet contain a 'Publisher Mapping' tab. Add columns Publisher Name, PID, Active to enable publisher selection. You can use manual PID entry meanwhile.")
    else:
        mapping = pd.read_excel(source, sheet_name="Publisher Mapping")
        mapping.columns = [str(c).strip() for c in mapping.columns]
        if not {"Publisher Name", "PID"}.issubset(mapping.columns):
            st.error("Publisher Mapping tab needs 'Publisher Name' and 'PID' columns.")
        else:
            if "Active" in mapping.columns:
                mapping = mapping[mapping["Active"].astype(str).str.strip().str.lower().isin(["true","1","yes","y"])]
            labels = {f"{r['Publisher Name']} — {r['PID']}": str(r["PID"]).strip() for _, r in mapping.iterrows()}
            selected = st.multiselect("Select publisher(s)", list(labels.keys()))
            pids = [labels[x] for x in selected]

st.subheader("Campaign-specific parameters")
parameters = get_campaign_parameters(rules, campaign)
parameter_values = {}
if not parameters:
    st.info("No additional user-input parameters are configured for this campaign. Only PID will be replaced.")
else:
    cols = st.columns(min(2, len(parameters)))
    for i, item in enumerate(parameters):
        with cols[i % len(cols)]:
            parameter_values[item["parameter"]] = st.text_input(
                f"{item['parameter']} (URL parameter)",
                value="",
                placeholder=f"Example: {item['example']}" if item["example"] else "Enter value",
                help="This value will be applied to every PID and every link in this batch."
            )

st.caption("Each campaign-specific parameter is entered once and shared across the entire batch.")
if st.button("Generate links", type="primary", use_container_width=True):
    if not pids:
        st.error("Enter or select at least one PID.")
    elif any(not str(v).strip() for v in parameter_values.values()):
        missing = [k for k,v in parameter_values.items() if not str(v).strip()]
        st.error("Please enter required campaign parameter(s): " + ", ".join(missing))
    else:
        try:
            result = generate_batch(samples, campaign, os_choice, link_type, pids, parameter_values)
            st.session_state["generated_result"] = result
        except Exception as exc:
            st.error(str(exc))

if "generated_result" in st.session_state:
    result = st.session_state["generated_result"]
    st.success(f"Generated {len(result)} link(s).")
    st.dataframe(result, use_container_width=True, hide_index=True)
    csv = result.to_csv(index=False).encode("utf-8-sig")
    xlsx_buffer = __import__("io").BytesIO()
    with pd.ExcelWriter(xlsx_buffer, engine="openpyxl") as writer:
        result.to_excel(writer, index=False, sheet_name="Generated Links")
    c1, c2 = st.columns(2)
    with c1:
        st.download_button("Download Excel", data=xlsx_buffer.getvalue(), file_name="generated_appsflyer_links.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
    with c2:
        st.download_button("Download CSV", data=csv, file_name="generated_appsflyer_links.csv", mime="text/csv", use_container_width=True)
