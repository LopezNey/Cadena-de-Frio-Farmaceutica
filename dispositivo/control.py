# control.py
# Lógica de control autónomo reactivo de la cámara fría.
# Este módulo NO toca hardware: solo decide. Por eso se puede probar en una PC
# con Python normal (ver tests/test_control.py).


class ControladorCamaraFria:
    def __init__(self, temp_min, temp_max, histeresis, lux_puerta, lecturas_alarma_puerta):
        self.temp_min = temp_min
        self.temp_max = temp_max
        self.histeresis = histeresis
        self.lux_puerta = lux_puerta
        self.lecturas_alarma_puerta = lecturas_alarma_puerta

        self.modo = "AUTO"              # AUTO = decide el sistema, MANUAL = decide la nube
        self.rele = False               # Estado del compresor
        self.condicion = "OK"           # OK, FRIO, CALIENTE, PUERTA, ERROR
        self.alarma_silenciada = False  # El botón ACK silencia el buzzer
        self.contador_puerta = 0        # Muestras seguidas con puerta abierta

    def evaluar(self, temp, lux):
        """Recibe una lectura y actualiza relé y condición.
        Retorna True si la condición cambió (para publicar un evento)."""
        condicion_anterior = self.condicion

        # 1) Puerta: cuenta lecturas consecutivas con luz dentro de la cámara
        if lux > self.lux_puerta:
            self.contador_puerta += 1
        else:
            self.contador_puerta = 0

        # 2) Compresor con histéresis (solo en modo AUTO)
        if self.modo == "AUTO" and temp is not None:
            if temp > self.temp_max - self.histeresis:
                self.rele = True        # Enfriar antes de pasar de 8 °C
            elif temp < self.temp_min + self.histeresis:
                self.rele = False       # Apagar antes de bajar de 2 °C
            # Entre ambos límites se mantiene el estado anterior

        # 3) Condición (orden = prioridad de la alarma)
        if temp is None:
            self.condicion = "ERROR"
        elif temp > self.temp_max:
            self.condicion = "CALIENTE"
        elif temp < self.temp_min:
            self.condicion = "FRIO"
        elif self.contador_puerta >= self.lecturas_alarma_puerta:
            self.condicion = "PUERTA"
        else:
            self.condicion = "OK"

        # Cuando la alarma termina, el silencio se reinicia para la próxima
        if self.condicion == "OK":
            self.alarma_silenciada = False

        return self.condicion != condicion_anterior

    def hay_alarma(self):
        return self.condicion != "OK"

    def buzzer_debe_sonar(self):
        return self.hay_alarma() and not self.alarma_silenciada

    def silenciar(self):
        self.alarma_silenciada = True

    def aplicar_comando(self, cmd, valor):
        """Aplica un comando remoto ya autenticado. Retorna (ok, mensaje)."""
        if cmd == "MODO" and valor in ("AUTO", "MANUAL"):
            self.modo = valor
        elif cmd == "RELE":
            if self.modo != "MANUAL":
                return False, "RELE solo se acepta en modo MANUAL"
            self.rele = bool(int(valor))
        elif cmd == "SILENCIAR":
            self.silenciar()
        elif cmd == "TEMP_MAX":
            nuevo = float(valor)
            if nuevo <= self.temp_min:
                return False, "TEMP_MAX debe ser mayor que TEMP_MIN"
            self.temp_max = nuevo
        else:
            return False, "Comando desconocido: " + str(cmd)
        return True, "OK"

    def estado(self):
        return {
            "modo": self.modo,
            "rele": self.rele,
            "condicion": self.condicion,
            "silenciada": self.alarma_silenciada,
            "temp_max": self.temp_max,
        }
