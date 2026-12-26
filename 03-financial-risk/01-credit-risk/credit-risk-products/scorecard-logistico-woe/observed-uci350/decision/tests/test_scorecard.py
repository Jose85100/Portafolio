"""python -m unittest discover -s <esta carpeta> -v"""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AQUI))
import scorecard as S  # noqa: E402


class Decision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.des, cls.val, cls.pru = S.particiones(S.cargar())
        cls.sc = S.ajustar(cls.des)

    def test_particiones_disjuntas_y_completas(self):
        ids = [set(x.ID) for x in (self.des, self.val, self.pru)]
        self.assertEqual(sum(map(len, ids)), 30000)
        self.assertEqual(len(set.union(*ids)), 30000)

    def test_puntaje_reproduce_la_pd(self):
        """El puntaje implica una PD; solo se aparta de la del modelo por el redondeo de los puntos."""
        momios = self.sc.momios_base * np.exp((self.sc.puntaje(self.pru) - self.sc.puntos_base) / self.sc.factor)
        np.testing.assert_allclose(1 / (1 + momios), self.sc.pd_(self.pru), atol=0.025)

    def test_mas_atraso_resta_puntos(self):
        t = self.sc.tabla_puntos()
        for v in S.VARIABLES:
            p = t[t.columna == v].sort_values("bin").puntos.to_numpy()
            self.assertTrue(p[-1] > p[0] if v == "LIMIT_BAL" else p[-1] < p[0], v)

    def test_valor_de_no_intervenir_es_cero(self):
        self.assertEqual(S.valor(self.pru, np.zeros(len(self.pru), bool), S.Supuestos()).sum(), 0)

    def test_sin_efectividad_nadie_se_interviene(self):
        s = S.Supuestos(efectividad=0.0)
        self.assertIsNone(S.corte_optimo(self.val, self.sc.puntaje(self.val), s))
        pol = S.politicas(self.pru, self.sc.puntaje(self.pru), self.sc.pd_(self.pru), None, s)
        self.assertFalse(pol["Corte de puntaje"].any() or pol["Pérdida esperada"].any())

    def test_resultados_publicados_coinciden(self):
        r = json.loads((AQUI / "resultados/resumen.json").read_text(encoding="utf-8"))
        s = S.Supuestos()
        corte = S.corte_optimo(self.val, self.sc.puntaje(self.val), s)
        self.assertEqual(corte, r["corte"])
        pol = S.politicas(self.pru, self.sc.puntaje(self.pru), self.sc.pd_(self.pru), corte, s)
        for k, x in pol.items():
            self.assertAlmostEqual(S.valor(self.pru, x, s).mean(), r["valor_por_cliente"][k], delta=1)


if __name__ == "__main__":
    unittest.main()
