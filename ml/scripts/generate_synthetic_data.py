from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data_generator import BengaluruMeterDataGenerator, GeneratorConfig


def main() -> None:
    output_dir = ROOT / "data" / "synthetic"
    generator = BengaluruMeterDataGenerator(GeneratorConfig())
    bundle = generator.write_bundle(output_dir)
    print(f"Generated synthetic bundle in {output_dir}")
    for name, frame in bundle.items():
        print(f"- {name}: {len(frame):,} rows")


if __name__ == "__main__":
    main()
