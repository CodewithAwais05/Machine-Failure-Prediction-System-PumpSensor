# Phase 01 Dashboard Guide

## Open the dashboard
- Install dependencies with `pip install -r requirements.txt`.
- Configure `PUMP_API_KEY` and `PUMP_API_BASE_URL` in `.env` or Streamlit Secrets.
- Start the app with `streamlit run app.py`; enter the workspace from the introduction screen.

## Use the workspace
- Choose a theme from the sidebar.
- Navigate Dashboard, Before vs After, Risk Inference, or Data & Report.
- Check the API connection status in the sidebar.

## Extraction settings
- Select the number of chronological partitions (1–24).
- Keep **Simulate dirty data** off for normal runs; it is a demo option.
- Adjust noise intensity only when the demo option is enabled.
- Select **Run pipeline with next chronological batch** to process the next batch.

The API must be reachable and its key valid. This guide documents existing controls; it does not change dashboard behaviour.
