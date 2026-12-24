"""Pruebas de la versión 2 del modelo de estrés (proyecto 01) y de su validación (proyecto 02)."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
for sub in ("", "01-riesgo-estres-consumo", "02-validacion-modelo-satelite"):
    sys.path.insert(0, str(RAIZ / sub))

import estres as E  # noqa: E402
import estres_v2 as E2  # noqa: E402
import validacion_v2 as W  # noqa: E402


class Version2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s, cls.p = E.series_consumo(), E.por_producto()
        cls.d = E.base_modelo(cls.s)
        cls.m = E2.ajustar(cls.d)
        cls.esc = E2.escenarios(cls.d)
        cls.proy = {k: E2.proyectar(cls.m, cls.d, v) for k, v in cls.esc.items()}

    def test_signos_y_estacionariedad(self):
        self.assertTrue((self.m.params[E2.REGRESORES] > 0).all())
        self.assertLess(abs(self.m.phi), 1)

    def test_dos_estimadores_coinciden(self):
        self.assertLess(W.replicar(self.d, self.m)["dif_en_errores_estandar"].abs().max(), 1)

    def test_corte_no_usa_datos_posteriores(self):
        alterado = self.d.copy()
        alterado.loc["2022-07":, ["y", "tpm", "crec"]] += 5
        np.testing.assert_allclose(E2.ajustar(alterado, "2022-06").params, E2.ajustar(self.d, "2022-06").params)

    def test_severo_repite_el_ciclo_y_supera_la_historia(self):
        i0 = self.d.index.get_loc(E2.inicio_ciclo(self.d))
        observado = self.d["tpm"].iloc[i0 + 12] - self.d["tpm"].iloc[i0]
        self.assertAlmostEqual(self.esc["Severo"]["tpm"].iloc[11] - self.d["tpm"].loc[self.m.fin], observado)
        self.assertGreater(self.proy["Severo"].max(), self.d["icv90"].max())

    def test_escenarios_ordenados(self):
        picos = [self.proy[k].max() for k in ("Base", "Adverso", "Severo")]
        self.assertEqual(picos, sorted(picos))

    def test_bandas_contienen_la_trayectoria_central(self):
        b = E2.bandas(self.m, self.d, self.esc["Severo"], n=1000)
        self.assertTrue(self.proy["Severo"].between(b["p05"], b["p95"]).all())

    def test_estres_inverso_alcanza_el_umbral(self):
        umbral = self.d["icv90"].max()
        a = E2.estres_inverso(self.m, self.d, umbral)
        f = self.esc["Base"].copy()
        f[E2.REGRESORES] += a * (self.esc["Severo"][E2.REGRESORES] - self.esc["Base"][E2.REGRESORES])
        self.assertAlmostEqual(E2.proyectar(self.m, self.d, f).max(), umbral, places=6)

    def test_resultados_publicados_coinciden_con_el_codigo(self):
        r = json.loads((RAIZ / "01-riesgo-estres-consumo/resultados/resumen_v2.json").read_text())
        for k, v in r["pico_por_escenario"].items():
            self.assertAlmostEqual(self.proy[k].max(), v, places=3)

    def test_mejora_fuera_de_tiempo(self):
        f = W.fuera_de_tiempo(self.d)
        rmse = lambda c: ((f[c] - f["observado"]) ** 2).mean()  # noqa: E731
        self.assertLess(rmse("version_2"), rmse("paseo_aleatorio"))
        self.assertLess(rmse("version_2"), rmse("desarrollador"))


if __name__ == "__main__":
    unittest.main()
