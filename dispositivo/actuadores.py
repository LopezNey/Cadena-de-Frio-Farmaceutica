# actuadores.py
# Control de los 4 actuadores: relé (compresor), buzzer PWM, LED RGB y LCD I2C.
from machine import Pin, PWM, I2C

import config
from lcd_i2c import LCD

_rele = Pin(config.PIN_RELE, Pin.OUT, value=0)
_buzzer = PWM(Pin(config.PIN_BUZZER))
_buzzer.duty_u16(0)
_led_r = Pin(config.PIN_LED_R, Pin.OUT)
_led_g = Pin(config.PIN_LED_G, Pin.OUT)
_led_b = Pin(config.PIN_LED_B, Pin.OUT)

try:
    _i2c = I2C(0, sda=Pin(config.PIN_I2C_SDA), scl=Pin(config.PIN_I2C_SCL), freq=400000)
    _lcd = LCD(_i2c, config.LCD_DIRECCION)
except OSError as err:
    print("LCD no encontrado:", err)
    _lcd = None

# Colores del semáforo de estado (R, G, B)
COLORES = {
    "OK": (0, 1, 0),        # Verde: temperatura en rango
    "FRIO": (0, 0, 1),      # Azul: por debajo de 2 °C (congela la vacuna)
    "CALIENTE": (1, 0, 0),  # Rojo: por encima de 8 °C
    "PUERTA": (1, 1, 0),    # Amarillo: puerta abierta mucho tiempo
    "ERROR": (1, 0, 1),     # Magenta: falla del sensor
}


def set_rele(encendido):
    _rele.value(1 if encendido else 0)


def rele_activo():
    return _rele.value() == 1


def set_buzzer(encendido, frecuencia=2000):
    """Buzzer por PWM: duty 50 % suena, duty 0 % silencio."""
    if encendido:
        _buzzer.freq(frecuencia)
        _buzzer.duty_u16(32768)
    else:
        _buzzer.duty_u16(0)


def set_led(estado):
    r, g, b = COLORES.get(estado, (0, 0, 0))
    _led_r.value(r)
    _led_g.value(g)
    _led_b.value(b)


def mostrar_lcd(linea1, linea2):
    if _lcd:
        _lcd.escribir(linea1, linea2)
