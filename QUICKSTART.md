# Quickstart

Clone or download the repository, then open a terminal in the repository root.

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the environment.

Windows:

```powershell
.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
source .venv/bin/activate
```

Install dependencies and run the verification workflow:

```bash
python -m pip install -r requirements.txt
pytest -q
python scripts/reproduce_all.py
```

Successful execution ends with:

```text
REPRODUCTION PASS
```

All generated outputs appear under `reproduced_results/`.
