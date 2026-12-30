# Mahjong Soul | Reproducing the portfolio

[Overview](README.md) · [Analysis](docs/Analysis.md) · [Product decisions](docs/product/Product_Decisions.md) · [Dashboard](visualization/Player_Research.html)

| Directory | Contents |
|---|---|
| docs | Analysis, limitations, product research and validation |
| data | Aggregate counts, language comparisons and screening metrics |
| sql | Schema, cohort queries and reference calculations |
| src | Python pipelines and historical code under legacy |
| tests | Unit tests and aggregate checks |
| visualization | Offline report, source template and Tableau exports |

## Offline checks

From the extracted root, use Python 3.13. The first command only needs the standard library.

```bash
python3 run.py check
```

This runs synthetic SQL cases, four real aggregate calculations and a chart check. To run all 22 tests and rebuild outputs, use a virtual environment with the project dependencies.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 run.py full
```

To keep rebuilt files, run `python3 run.py export rebuilt` instead of full. Choose a new folder name. The command writes one HTML dashboard and three Tableau CSVs.

## How paths work

Run commands through [run.py](run.py). [layout.csv](layout.csv) maps the categorized files to their original execution paths. Each check stages temporary copies and verifies both frozen annotation script hashes. To inspect the original runtime layout, use `python3 run.py prepare scratch` with a new destination. References to stage in historical methods refer to scratch/stage. Running individual source files directly in their reading folders can break imports and relative paths.

The distributed files support aggregate verification. Raw reviews, account identifiers and the private SQLite database are excluded. Rebuilding individual records and refitting models require separate private inputs. Historical scripts may contact Steam when run directly. None of the commands above collects reviews.
