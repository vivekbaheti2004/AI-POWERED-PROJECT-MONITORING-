# Dataset Documentation

## Synthetic demonstration dataset

The repository does not claim to contain verified government project records.

- Generator: `data/synthetic/generate_synthetic.py`
- Intended use: application demonstration and local ML development
- Label: every row has `Synthetic=true`
- Data origin: `Synthetic demonstration data`
- Real-world use: no
- License: repository-generated synthetic data
- Default rows: 500 plus duplicate demonstration rows
- Deterministic seed: 26103

## Source research status

The project should replace this data with a downloadable, licensed public dataset only after:

1. Publisher and dataset page are verified.
2. The license permits the intended use.
3. Schema and update frequency are documented.
4. Missing values and inconsistent records are profiled.
5. Historical outcomes are confirmed.
6. Prediction-date fields are isolated from future outcome fields.

## Leakage controls

Cost, delay, and risk targets must use information available at `Snapshot_Date`. Final expenditure and final outcome fields cannot enter model inputs.
