from __future__ import annotations

import importlib.util
from pathlib import Path


BASE = Path(__file__).resolve().parent
GENERATOR = BASE / "generate-d0-v3-contract.py"
OUTPUT = BASE / "exp016-d0-compiler-observation-contract-v3-posixfix.generated.json"

spec = importlib.util.spec_from_file_location("d0_v3_contract_generator", GENERATOR)
if spec is None or spec.loader is None:
    raise RuntimeError("could not load deterministic v3 contract generator")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.OUTPUT = OUTPUT
module.main()
