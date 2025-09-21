# Phase 11 Data Layout

This directory holds test inputs, snapshots, outputs, and reports for Phase 11 experiments.

Structure
- urls/ — curated URL lists (format: `id<TAB>url`).
- snapshots/ — saved HTML/DOM for offline replay.
- outputs/ — experiment outputs grouped by variant/profile.
- reports/ — summaries and matrices.

Commands
- Export URLs from DB: `python3 scripts/export_urls.py --result relevant --limit 100 --out phase11-data/urls/relevant.txt`
- Snapshot: `bench snapshot --urls phase11-data/urls/relevant.txt --out phase11-data/snapshots --profile phase11-profiles/site-profiles/medium.yaml`
- Replay: `bench replay --snapshots phase11-data/snapshots --profile phase11-profiles/site-profiles/medium.yaml --variant phase11-profiles/variants/v1.yaml --out phase11-data/outputs/v1`

