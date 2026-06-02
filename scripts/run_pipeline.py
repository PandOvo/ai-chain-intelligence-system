from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ai_chain_intel.pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Run AI chain intelligence pipeline")
    parser.add_argument("--fetch-live", action="store_true", help="Fetch RSS events from config/sources.json")
    args = parser.parse_args()

    result = run_pipeline(fetch_live=args.fetch_live)
    print("AI chain intelligence pipeline completed")
    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()

