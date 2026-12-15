from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
import pandas as pd

def _norm(value):
    return str(value).strip().lower() if pd.notna(value) else ""

def load_reference(source):
    """Load the two reference tabs from an Excel file or Google Sheets-exported workbook."""
    xls = pd.ExcelFile(source)
    sample_tab = next((s for s in xls.sheet_names if s.strip().lower() == "sample link"), None)
    param_tab = next((s for s in xls.sheet_names if s.strip().lower() == "parameter type"), None)
    if not sample_tab or not param_tab:
        raise ValueError("Reference workbook must contain 'Sample Link' and 'Parameter Type' tabs.")

    samples = pd.read_excel(source, sheet_name=sample_tab)
    rules = pd.read_excel(source, sheet_name=param_tab)
    samples.columns = [str(c).strip() for c in samples.columns]
    rules.columns = [str(c).strip() for c in rules.columns]

    required_sample = {"Campaign Name", "OS", "Link Type", "Sample Link"}
    required_rules = {"Campaign Name", "Paramter for user input", "Example"}
    if not required_sample.issubset(samples.columns):
        raise ValueError(f"'Sample Link' needs columns: {', '.join(sorted(required_sample))}")
    if not required_rules.issubset(rules.columns):
        raise ValueError(f"'Parameter Type' needs columns: {', '.join(sorted(required_rules))}")

    samples = samples.dropna(subset=["Campaign Name", "OS", "Link Type", "Sample Link"]).copy()
    rules = rules.dropna(subset=["Campaign Name", "Paramter for user input"]).copy()
    return samples, rules

def get_campaign_parameters(rules, campaign):
    rows = rules[rules["Campaign Name"].astype(str).str.strip().str.casefold() == campaign.strip().casefold()]
    result = []
    for _, row in rows.iterrows():
        key = str(row["Paramter for user input"]).strip()
        example = "" if pd.isna(row.get("Example")) else str(row.get("Example")).strip()
        if key:
            result.append({"parameter": key, "example": example})
    return result

def available_campaigns(samples):
    return sorted(samples["Campaign Name"].astype(str).str.strip().unique().tolist())

def available_link_types(samples, campaign):
    rows = samples[samples["Campaign Name"].astype(str).str.strip().str.casefold() == campaign.strip().casefold()]
    return sorted(rows["Link Type"].astype(str).str.strip().unique().tolist())

def _find_template(samples, campaign, os_choice, link_type):
    rows = samples[
        (samples["Campaign Name"].astype(str).str.strip().str.casefold() == campaign.strip().casefold()) &
        (samples["OS"].astype(str).str.strip().str.casefold() == os_choice.strip().casefold()) &
        (samples["Link Type"].astype(str).str.strip().str.casefold() == link_type.strip().casefold())
    ]
    if rows.empty:
        raise ValueError(f"No template found for {campaign} / {os_choice} / {link_type}. Check the Sample Link tab.")
    return str(rows.iloc[0]["Sample Link"]).strip()

def _replace_query_parameters(url, replacements):
    parts = urlsplit(url)
    query = parse_qsl(parts.query, keep_blank_values=True)
    seen = set()
    updated = []
    for key, value in query:
        if key in replacements:
            updated.append((key, str(replacements[key])))
            seen.add(key)
        else:
            updated.append((key, value))
    # If configured parameter is not already present in the template, add it.
    for key, value in replacements.items():
        if key not in seen and key not in [k for k, _ in query]:
            updated.append((key, str(value)))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(updated, doseq=True, safe="{}"), parts.fragment))

def generate_one(template, pid, parameter_values):
    replacements = {"pid": pid}
    replacements.update({str(k): str(v) for k, v in parameter_values.items() if v is not None})
    return _replace_query_parameters(template, replacements)

def generate_batch(samples, campaign, os_choice, link_type, pids, parameter_values):
    """Generate one link per PID, or two links per PID for Both + Normal."""
    output = []
    if os_choice == "Both" and link_type.strip().casefold() == "normal":
        os_targets = ["AOS", "IOS"]
    elif link_type.strip().casefold() == "onelink":
        # OneLink is a single template, even if the template's OS field is Both.
        os_targets = ["Both"]
    else:
        os_targets = [os_choice]

    for pid in pids:
        for target_os in os_targets:
            template = _find_template(samples, campaign, target_os, link_type)
            link = generate_one(template, pid, parameter_values)
            output.append({
                "Campaign": campaign,
                "PID": pid,
                "OS": target_os,
                "Link Type": link_type,
                **parameter_values,
                "Generated Link": link
            })
    return pd.DataFrame(output)
