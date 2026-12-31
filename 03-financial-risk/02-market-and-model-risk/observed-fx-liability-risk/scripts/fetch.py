"""Descarga una copia nueva de la TRM histórica SFC, sin reemplazar la anterior."""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from data_fx import build_series


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, help="Directorio nuevo de salida")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=False)
    params = {"$select": "valor,vigenciadesde,vigenciahasta",
              "$where": "vigenciadesde >= '2018-01-01T00:00:00' AND vigenciadesde < '2026-01-01T00:00:00'",
              "$order": "vigenciadesde ASC", "$limit": 5000}
    url = "https://www.datos.gov.co/resource/32sa-8pi3.json?" + urlencode(params)
    with urlopen(Request(url, headers={"User-Agent": "Portafolio-research/1.0"}), timeout=60) as response:
        raw = response.read()
    records = json.loads(raw)
    if not isinstance(records, list) or not records or len(records) >= 5000:
        raise ValueError("Respuesta vacía, inválida o posiblemente truncada")
    (out / "raw.json").write_bytes(raw)
    series = build_series(out)
    manifest = {"source": "Superintendencia Financiera de Colombia, TRM",
                "dataset": "https://www.datos.gov.co/d/32sa-8pi3", "url": url,
                "retrieved_utc": datetime.now(timezone.utc).isoformat(),
                "license": "CC BY-SA 4.0", "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
                "transformations": "Fechas de vigencia a ISO día, valor numérico y orden ascendente.",
                "files": {"raw.json": hashlib.sha256(raw).hexdigest(),
                          "trm.csv": hashlib.sha256(series.read_bytes()).hexdigest()}}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
