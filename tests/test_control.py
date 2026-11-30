# test_control.py
# Pruebas de la lógica de control (se ejecutan en la PC, sin hardware).
# Uso (desde la raíz del proyecto):  python -m unittest discover tests
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "dispositivo"))
from control import ControladorCamaraFria  # noqa: E402


def nuevo():
    return ControladorCamaraFria(2.0, 8.0, 0.5, 200, 3)


class TestControl(unittest.TestCase):
    def test_rango_normal(self):
        c = nuevo()
        c.evaluar(5.0, 10)
        self.assertEqual(c.condicion, "OK")
        self.assertFalse(c.buzzer_debe_sonar())

    def test_histeresis_del_compresor(self):
        c = nuevo()
        c.evaluar(7.6, 10)          # > 7.5 -> enciende
        self.assertTrue(c.rele)
        c.evaluar(5.0, 10)          # en medio -> se mantiene encendido
        self.assertTrue(c.rele)
        c.evaluar(2.4, 10)          # < 2.5 -> apaga
        self.assertFalse(c.rele)
        c.evaluar(5.0, 10)          # en medio -> se mantiene apagado
        self.assertFalse(c.rele)

    def test_alarma_caliente_y_silencio(self):
        c = nuevo()
        self.assertTrue(c.evaluar(9.0, 10))   # cambia la condición
        self.assertEqual(c.condicion, "CALIENTE")
        self.assertTrue(c.buzzer_debe_sonar())
        c.silenciar()
        self.assertFalse(c.buzzer_debe_sonar())
        c.evaluar(5.0, 10)
        self.assertFalse(c.alarma_silenciada)  # se rearma al normalizar

    def test_puerta_abierta_requiere_3_lecturas(self):
        c = nuevo()
        c.evaluar(5.0, 500)
        c.evaluar(5.0, 500)
        self.assertEqual(c.condicion, "OK")
        c.evaluar(5.0, 500)
        self.assertEqual(c.condicion, "PUERTA")

    def test_falla_sensor(self):
        c = nuevo()
        c.evaluar(None, 10)
        self.assertEqual(c.condicion, "ERROR")

    def test_rele_solo_en_manual(self):
        c = nuevo()
        ok, _ = c.aplicar_comando("RELE", "1")
        self.assertFalse(ok)
        c.aplicar_comando("MODO", "MANUAL")
        ok, _ = c.aplicar_comando("RELE", "1")
        self.assertTrue(ok)
        self.assertTrue(c.rele)
        c.evaluar(1.0, 10)          # en MANUAL el sistema no apaga el relé
        self.assertTrue(c.rele)

    def test_temp_max_invalida(self):
        c = nuevo()
        ok, _ = c.aplicar_comando("TEMP_MAX", "1.0")
        self.assertFalse(ok)
        self.assertEqual(c.temp_max, 8.0)


if __name__ == "__main__":
    unittest.main()
