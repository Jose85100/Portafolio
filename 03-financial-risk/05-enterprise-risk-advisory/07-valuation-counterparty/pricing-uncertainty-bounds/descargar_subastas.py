#!/usr/bin/env python3
"""Descarga subastas de notas y bonos nominales del Tesoro de EE. UU. desde la API abierta de Fiscal Data.

La API no pide clave y sus datos son de uso libre: https://fiscaldata.treasury.gov/api-documentation/
Escribe datos/subastas_tesoro.csv y datos/manifiesto.json. El notebook lee esos archivos y no necesita internet.
"""
import csv
import datetime as dt
import hashlib
import json
import urllib.parse
import urllib.request
from pathlib import Path

URL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query"
CAMPOS = ["cusip", "security_type", "original_security_term", "reopening", "auction_date", "issue_date", "maturity_date",
          "int_rate", "low_yield", "avg_med_yield", "high_yield", "high_price", "bid_to_cover_ratio", "offering_amt",
          "inflation_index_security", "floating_rate"]
DESDE = "2010-01-01"


def descargar(hasta: str) -> list[dict]:
    filas, pagina = [], 1
    while True:
        consulta = urllib.parse.urlencode({
            "fields": ",".join(CAMPOS), "sort": "auction_date,cusip", "page[size]": 1000, "page[number]": pagina,
            "filter": f"security_type:in:(Note,Bond),auction_date:gte:{DESDE},auction_date:lte:{hasta}"})
        with urllib.request.urlopen(f"{URL}?{consulta}", timeout=60) as r:
            cuerpo = json.load(r)
        filas += cuerpo["data"]
        if pagina >= cuerpo["meta"]["total-pages"]:
            return filas
        pagina += 1


def main():
    hoy = dt.datetime.now(dt.timezone.utc)
    filas = descargar(hoy.date().isoformat())
    # Solo nominales de tasa fija con resultado publicado: TIPS y notas flotantes no comparan rendimientos nominales.
    utiles = [f for f in filas if f["inflation_index_security"] != "Yes" and f["floating_rate"] != "Yes"
              and "null" not in (f["high_yield"], f["avg_med_yield"], f["low_yield"], f["int_rate"])]
    if not utiles:
        raise ValueError("la API no devolvió subastas con resultados")
    destino = Path(__file__).resolve().parent / "datos"
    destino.mkdir(exist_ok=True)
    salida = destino / "subastas_tesoro.csv"
    with salida.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, CAMPOS[:-2], extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(utiles)
    manifiesto = {"fuente": URL, "consultado_utc": hoy.isoformat(timespec="seconds"), "filas_recibidas": len(filas),
                  "filas_usadas": len(utiles), "primera_subasta": utiles[0]["auction_date"], "ultima_subasta": utiles[-1]["auction_date"],
                  "sha256_csv": hashlib.sha256(salida.read_bytes()).hexdigest()}
    (destino / "manifiesto.json").write_text(json.dumps(manifiesto, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifiesto, indent=2))


if __name__ == "__main__":
    main()
