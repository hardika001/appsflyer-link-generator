# AppsFlyer Link Generator – Version 1.0

## What's included
- Reads your existing `Sample Link` and `Parameter Type` tabs.
- Replaces `pid` for every generated link.
- Displays campaign-specific input fields based on `Parameter Type`.
- Applies each entered parameter value to every PID in the batch.
- `Both + Normal` creates separate AOS and IOS links for every PID.
- `Onelink` uses the single template whose OS value is `Both`.
- Supports manual PID entry now; publisher mapping is enabled by adding an optional `Publisher Mapping` tab.

## Run locally (Windows)
1. Install Python 3.10 or newer.
2. Extract the project ZIP.
3. Open Command Prompt in the project folder.
4. Run:
   ```bash
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   streamlit run app.py
   ```
5. The app opens in your browser.

## Updating campaign references
Replace `data/AF Link Reference Sheet.xlsx` with your latest workbook, or upload a newer workbook using the app's sidebar.

Required existing tabs and columns:
- `Sample Link`: Campaign Name, OS, Link Type, Sample Link
- `Parameter Type`: Campaign Name, Paramter for user input, Example

Optional third tab:
- `Publisher Mapping`: Publisher Name, PID, Active

## Current limitations / next step
This first version reads an Excel workbook. The next integration step is connecting a Google Sheet as the live source of truth using a private Google Sheets API connection. Do not make the sheet publicly editable or put API credentials in the workbook.
