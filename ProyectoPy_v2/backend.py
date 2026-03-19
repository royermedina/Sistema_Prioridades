from datetime import datetime

# Clase para los datos del usuario
class Usuario:
    def __init__(self, id_usuario, nombre, telefono):
        self.id_usuario = id_usuario
        self.nombre     = nombre
        self.telefono   = telefono

# Clase para el registro de interes en la fila
class RegistroInteres:
    def __init__(self, id_registro, usuario, concierto):
        self.id_registro  = id_registro
        self.usuario      = usuario
        self.concierto    = concierto
        self.hora_entrada = datetime.now().strftime("%H:%M:%S")
        self.posicion     = 0

# Nodo para la lista enlazada
class Nodo:
    def __init__(self, registro):
        self.registro   = registro
        self.siguiente  = None

# Gestion de cola FIFO (fila de interes)
class FilaInteres:
    def __init__(self):
        self.frente  = None
        self.final   = None
        self.tamanio = 0

    def esta_vacia(self):
        return self.frente is None

    def encolar(self, registro):
        nodo = Nodo(registro)
        if self.esta_vacia():
            self.frente = nodo
            self.final  = nodo
        else:
            self.final.siguiente = nodo
            self.final = nodo
        self.tamanio += 1
        self._recalcular()

    def salir(self, id_registro):
        if self.esta_vacia():
            return False
        if self.frente.registro.id_registro == id_registro:
            self.frente = self.frente.siguiente
            if self.frente is None:
                self.final = None
            self.tamanio -= 1
            self._recalcular()
            return True
        actual = self.frente
        while actual.siguiente:
            if actual.siguiente.registro.id_registro == id_registro:
                if actual.siguiente == self.final:
                    self.final = actual
                actual.siguiente = actual.siguiente.siguiente
                self.tamanio -= 1
                self._recalcular()
                return True
            actual = actual.siguiente
        return False

    def _recalcular(self):
        actual, pos = self.frente, 1
        while actual:
            actual.registro.posicion = pos
            pos += 1
            actual = actual.siguiente

    def lista(self):
        resultado, actual = [], self.frente
        while actual:
            resultado.append(actual.registro)
            actual = actual.siguiente
        return resultado

    def buscar_por_usuario(self, id_usuario):
        actual = self.frente
        while actual:
            if actual.registro.usuario.id_usuario == id_usuario:
                return actual.registro
            actual = actual.siguiente
        return None

# Clase principal que mantiene el estado global del sistema
class GestionBackend:
    def __init__(self):
        # Fechas de conciertos: 21, 22 y 23 de marzo 2026
        # Fechas de apertura de preventa: 20 y 21 de marzo 2026
        self.conciertos = [
            {
                "id": 1,
                "nombre": "Bad Bunny - World's Hottest Tour",
                "fecha_concierto": "2026-03-21",
                "apertura_preventa": "2026-03-20 10:00:00",
                "lugar": "El Campin, Bogota",
                "fila": FilaInteres()
            },
            {
                "id": 2,
                "nombre": "Karol G - Manana Sera Bonito Tour",
                "fecha_concierto": "2026-03-22",
                "apertura_preventa": "2026-03-20 14:00:00",
                "lugar": "Movistar Arena, Medellin",
                "fila": FilaInteres()
            },
            {
                "id": 3,
                "nombre": "Maluma - Don Juan World Tour",
                "fecha_concierto": "2026-03-23",
                "apertura_preventa": "2026-03-21 10:00:00",
                "lugar": "Coliseo Live, Cali",
                "fila": FilaInteres()
            },
            {
                "id": 4,
                "nombre": "J Balvin - Rumba Tour",
                "fecha_concierto": "2026-03-23",
                "apertura_preventa": "2026-03-21 16:00:00",
                "lugar": "Plaza Mayor, Medellin",
                "fila": FilaInteres()
            },
        ]
        self.usuarios_db   = {}
        self.cont_usuarios = [1]
        self.cont_regs     = [1]
        self.sesion        = {"usuario": None, "registro": None}

    def buscar_en_filas(self, id_usuario):
        for c in self.conciertos:
            r = c["fila"].buscar_por_usuario(id_usuario)
            if r:
                return c, r
        return None, None
