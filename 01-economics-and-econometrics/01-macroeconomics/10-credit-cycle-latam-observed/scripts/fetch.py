"""Descarga un snapshot nuevo. Nunca sobrescribe el snapshot versionado."""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from data import COUNTRIES, INDICATORS, build_panel


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, help="Directorio nuevo de salida")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=False)
    (out / "raw").mkdir()
    manifest = {"source": "World Bank, World Development Indicators",
                "retrieved_utc": datetime.now(timezone.utc).isoformat(),
                "license": "CC BY 4.0, subject to source-specific terms",
                "terms": "https://data.worldbank.org/summary-terms-of-use",
                "countries": list(COUNTRIES), "years": [2000, 2024], "files": {}}
    for code in INDICATORS.values():
        url = ("https://api.worldbank.org/v2/country/" + ";".join(COUNTRIES)
               + "/indicator/" + code + "?source=2&date=2000:2024&format=json&per_page=1000")
        with urlopen(Request(url, headers={"User-Agent": "Portafolio-research/1.0"}), timeout=60) as response:
            payload = response.read()
        parsed = json.loads(payload)
        if not isinstance(parsed, list) or len(parsed) != 2:
            raise ValueError("Respuesta inválida: " + code)
        name = "raw/" + code + ".json"
        (out / name).write_bytes(payload)
        manifest["files"][name] = {"url": url, "sha256": hashlib.sha256(payload).hexdigest(),
                                   "source_lastupdated": parsed[0].get("lastupdated")}
    panel = build_panel(out)
    manifest["files"]["panel.csv"] = {"sha256": hashlib.sha256(panel.read_bytes()).hexdigest()}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
