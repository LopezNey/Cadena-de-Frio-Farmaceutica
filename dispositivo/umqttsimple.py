# umqttsimple.py
# Cliente MQTT 3.1.1 mínimo (QoS 0) para MicroPython.
# Se incluye porque el firmware actual de la Pico W ya no trae "umqtt.simple".
# Misma interfaz que umqtt.simple: set_callback, connect, subscribe, publish,
# check_msg, ping y disconnect.
import socket
import struct


class MQTTException(Exception):
    pass


def _texto(dato):
    """Acepta str o bytes y devuelve bytes."""
    return dato.encode() if isinstance(dato, str) else dato


def _con_largo(dato):
    """Cadena MQTT: 2 bytes de longitud + contenido."""
    dato = _texto(dato)
    return struct.pack("!H", len(dato)) + dato


def _largo_restante(n):
    """Codifica el 'remaining length' de MQTT (7 bits por byte)."""
    salida = bytearray()
    while True:
        byte = n & 0x7F
        n >>= 7
        if n:
            byte |= 0x80
        salida.append(byte)
        if not n:
            return bytes(salida)


class MQTTClient:
    def __init__(self, client_id, server, port=1883, keepalive=0):
        self.client_id = client_id
        self.server = server
        self.port = port
        self.keepalive = keepalive
        self.sock = None
        self.cb = None
        self.pid = 0

    def set_callback(self, funcion):
        self.cb = funcion

    # ---------- Envío / recepción de bajo nivel ----------
    def _enviar(self, tipo, cuerpo=b""):
        self.sock.send(bytes([tipo]) + _largo_restante(len(cuerpo)) + cuerpo)

    def _leer(self, n):
        datos = b""
        while len(datos) < n:
            parte = self.sock.recv(n - len(datos))
            if not parte:
                raise OSError("Conexion cerrada por el broker")
            datos += parte
        return datos

    def _leer_largo(self):
        n, desplazamiento = 0, 0
        while True:
            byte = self._leer(1)[0]
            n |= (byte & 0x7F) << desplazamiento
            if not byte & 0x80:
                return n
            desplazamiento += 7

    # ---------- API pública ----------
    def connect(self, clean_session=True):
        direccion = socket.getaddrinfo(self.server, self.port)[0][-1]
        self.sock = socket.socket()
        self.sock.settimeout(10)        # Si el broker no responde en 10 s, se rinde
        try:
            self.sock.connect(direccion)
            cuerpo = (_con_largo("MQTT") + bytes([4, 0x02 if clean_session else 0])
                      + struct.pack("!H", self.keepalive) + _con_largo(self.client_id))
            self._enviar(0x10, cuerpo)                 # CONNECT
            respuesta = self._leer(4)                  # CONNACK: 20 02 flags codigo
        except OSError:
            self.sock.close()
            raise                                      # main.py reintentará en 10 s
        if respuesta[0] != 0x20 or respuesta[3] != 0:
            self.sock.close()
            raise MQTTException("Broker rechazo la conexion: " + str(respuesta[3]))
        self.sock.settimeout(None)      # Conectado: volver a modo bloqueante normal
        return False

    def disconnect(self):
        try:
            self._enviar(0xE0)                         # DISCONNECT
        finally:
            self.sock.close()

    def ping(self):
        self._enviar(0xC0)                             # PINGREQ

    def publish(self, topic, msg, retain=False):
        cuerpo = _con_largo(topic) + _texto(msg)
        self._enviar(0x30 | (1 if retain else 0), cuerpo)   # PUBLISH QoS 0

    def subscribe(self, topic):
        self.pid = self.pid % 65535 + 1
        cuerpo = struct.pack("!H", self.pid) + _con_largo(topic) + bytes([0])
        self._enviar(0x82, cuerpo)                     # SUBSCRIBE QoS 0
        while True:                                    # Esperar el SUBACK
            tipo = self.wait_msg()
            if tipo == 0x90:
                return

    def _procesar(self, tipo):
        """Lee el resto de un paquete cuyo primer byte ya llegó."""
        largo = self._leer_largo()
        cuerpo = self._leer(largo) if largo else b""
        if tipo & 0xF0 == 0x30 and self.cb:            # PUBLISH entrante
            largo_topic = struct.unpack("!H", cuerpo[:2])[0]
            inicio = 2 + largo_topic + (2 if tipo & 0x06 else 0)   # QoS>0 trae packet id
            self.cb(cuerpo[2:2 + largo_topic], cuerpo[inicio:])
        return tipo & 0xF0

    def wait_msg(self):
        """Espera y procesa UN paquete (bloqueante). Retorna su tipo."""
        return self._procesar(self._leer(1)[0])

    def check_msg(self):
        """Revisa si llegó algo SIN bloquear. Si no hay nada, retorna None."""
        self.sock.setblocking(False)
        try:
            primero = self.sock.recv(1)
        except OSError:
            return None                                # No hay datos: normal
        finally:
            self.sock.setblocking(True)
        if primero is None:                            # Algunos puertos retornan None
            return None
        if not primero:
            raise OSError("Conexion cerrada por el broker")
        return self._procesar(primero[0])
