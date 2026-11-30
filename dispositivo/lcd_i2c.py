# lcd_i2c.py
# Controlador mínimo para LCD 16x2 HD44780 con adaptador I2C PCF8574.
# El PCF8574 expone 8 bits: P0=RS, P1=RW, P2=EN, P3=Luz de fondo, P4-P7=datos.
# El LCD se maneja en modo de 4 bits: cada byte se envía en dos "nibbles".
import time

RS = 0x01
EN = 0x04
LUZ = 0x08


class LCD:
    def __init__(self, i2c, direccion=0x27):
        self.i2c = i2c
        self.dir = direccion
        time.sleep_ms(50)
        # Secuencia de arranque del HD44780 en modo 4 bits
        for _ in range(3):
            self._nibble(0x30)
            time.sleep_ms(5)
        self._nibble(0x20)
        self._comando(0x28)   # 2 líneas, fuente 5x8
        self._comando(0x0C)   # Display encendido, sin cursor
        self._comando(0x06)   # Cursor avanza a la derecha
        self.limpiar()

    def _escribir_i2c(self, dato):
        self.i2c.writeto(self.dir, bytes([dato | LUZ]))

    def _nibble(self, dato, rs=0):
        # Pulso en EN para que el LCD "capture" los 4 bits altos
        self._escribir_i2c(dato | rs | EN)
        self._escribir_i2c(dato | rs)

    def _enviar(self, byte, rs=0):
        self._nibble(byte & 0xF0, rs)
        self._nibble((byte << 4) & 0xF0, rs)

    def _comando(self, cmd):
        self._enviar(cmd)
        time.sleep_ms(2)

    def limpiar(self):
        self._comando(0x01)

    def escribir(self, linea1, linea2=""):
        """Escribe dos líneas completas (rellena con espacios a 16 chars)."""
        for direccion_ddram, texto in ((0x80, linea1), (0xC0, linea2)):
            self._comando(direccion_ddram)
            for caracter in "{:<16}".format(texto[:16]):
                self._enviar(ord(caracter), RS)
