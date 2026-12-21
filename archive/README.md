# Archive

Nothing in this folder is used by the current Climate Radar (V2.4). Files are kept here for reference instead of being deleted.

| Path | What it is | Why archived |
|---|---|---|
| `v2.1/index.html` | The page before the V2.4 rework | Replaced by `/index.html` |
| `v2.1/README.md`, `v2.1/CHANGELOG.md`, `v2.1/CONTRIBUTING.md` | Root README and changelog as they were for V2.1 | README and contributing guide rewritten for V2.4; changelog continues in `/CHANGELOG.md` |
| `v2.1/docs/*.md` | Architecture, keyword guide, signal taxonomy and user guide for V2.1 | Rewritten for V2.4 in `/docs` (the taxonomy's risk and category definitions are unchanged) |
| `scripts/export_report.py` | Text/Markdown export of the built-in signals | V2.4 has no built-in signals; signals come from live scans, and the page exports its own PDF |
| `scripts/validate_links.py` | Link checker for the built-in signals | Same reason |
| `config/radar_config.json` | Platform settings for V2.1 | Never read by the page; values are out of date |
| `data/signal_template.json` | Template for typing signals into `index.html` | Signals are no longer typed in by hand |

To restore a file, move it back to its original folder (shown by its path here without `archive/` or `v2.1/`).
