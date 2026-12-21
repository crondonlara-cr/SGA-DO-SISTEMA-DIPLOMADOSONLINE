from abc import ABC, abstractmethod
from collections import deque
import os
import tempfile

CEDULA_MINIMA = 1
CEDULA_MAXIMA = 40_000_000
PREFIJO_CEDULA = "V-"
CANTIDAD_NOTAS_BASE = 3
NOTA_INICIAL = 0
NOTA_MINIMA = 0
NOTA_MAXIMA = 20
NOTA_MINIMA_CURSO = 10
NOTA_MINIMA_DIPLOMADO = 14
NOTA_MINIMA_BOOTCAMP = 14

PROGRAMAS_PERMITIDOS = ("Curso", "Diplomado", "Bootcamp")
PROGRAMA_POR_DEFECTO = "Curso"
ESPECIALIDADES_PERMITIDAS = (
    "Ingeniero",
    "Licenciado",
    "TSU",
)

DOMINIOS_CORREO_VALIDOS = (
    "gmail.com",
    "hotmail.com",
    "outlook.com",
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_ALUMNOS = os.path.join(BASE_DIR, "alumnos.txt")
ARCHIVO_PROFESORES = os.path.join(BASE_DIR, "profesores.txt")
ARCHIVO_CERTIFICADOS = os.path.join(BASE_DIR, "certificados_pendientes.txt")
SEPARADOR_CAMPOS = ","
SEPARADOR_NOTAS = ","

_MTIME_ALUMNOS: int | None = None
_MTIME_PROFESORES: int | None = None


def _normalizar_numero_nota(valor: float) -> int | float:
  return int(valor) if float(valor).is_integer() else float(valor)


def _obtener_mtime_ns(ruta_archivo: str) -> int | None:
  try:
    return os.stat(ruta_archivo).st_mtime_ns
  except OSError:
    return None


def _escribir_atomico_texto(ruta_archivo: str, contenido: str) -> None:
  directorio = os.path.dirname(os.path.abspath(ruta_archivo)) or "."
  os.makedirs(directorio, exist_ok=True)
  fd, ruta_temporal = tempfile.mkstemp(prefix=".tmp_", suffix=".txt", dir=directorio)
  try:
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as archivo:
      archivo.write(contenido)
      archivo.flush()
      os.fsync(archivo.fileno())
    os.replace(ruta_temporal, ruta_archivo)
    dir_fd = os.open(directorio, os.O_RDONLY)
    try:
      os.fsync(dir_fd)
    finally:
      os.close(dir_fd)
  except Exception:
    if os.path.exists(ruta_temporal):
      try:
        os.remove(ruta_temporal)
      except OSError:
        pass
    raise


def normalizar_cedula_v(valor: str) -> str:
  if not isinstance(valor, str):
    raise ValueError("La cédula debe ser un texto numérico.")
  texto = valor.strip()
  if texto.lower().startswith("v-"):
    texto = texto[2:].strip()
  if not texto.isdigit():
    raise ValueError(
        "La cédula solo debe contener números positivos (sin negativos,"
        " texto ni caracteres especiales)."
    )
  numero_cedula = int(texto)
  if numero_cedula < CEDULA_MINIMA or numero_cedula > CEDULA_MAXIMA:
    raise ValueError(
        f"La cédula debe estar entre {CEDULA_MINIMA} y {CEDULA_MAXIMA}."
    )
  return f"{PREFIJO_CEDULA}{numero_cedula}"


def validar_texto_coherente(valor: str, campo: str, min_letras: int = 2) -> str:
  if not isinstance(valor, str):
    raise ValueError(f"El campo '{campo}' debe ser una cadena de texto.")
  texto_correcto = " ".join(valor.strip().split())
  if not texto_correcto:
    raise ValueError(f"El campo '{campo}' no puede estar vacío.")
  for caracter in texto_correcto:
    if not (caracter.isalpha() or caracter.isspace()):
      raise ValueError(
          f"El campo '{campo}' solo debe contener letras y espacios (sin"
          " números ni caracteres especiales)."
      )
  cantidad_letras = sum(1 for c in texto_correcto if c.isalpha())
  if cantidad_letras < min_letras:
    raise ValueError(
        f"El campo '{campo}' debe tener al menos {min_letras} letras para ser"
        " coherente."
    )
  return texto_correcto


def validar_correo_texto(valor: str) -> str:
  if not isinstance(valor, str):
    raise ValueError("El correo debe ser una cadena de texto.")
  correo_correcto = valor.strip().lower()
  if not correo_correcto or any(c.isspace() for c in correo_correcto):
    raise ValueError(
        "El correo no puede estar vacío ni contener espacios en blanco."
    )
  if correo_correcto.count("@") != 1:
    raise ValueError("El correo debe contener un único '@'.")

  usuario, dominio = correo_correcto.split("@")
  if not usuario or dominio not in DOMINIOS_CORREO_VALIDOS:
    raise ValueError(
        "Correo inválido. Use un dominio válido"
        f" ({', '.join(DOMINIOS_CORREO_VALIDOS)})."
    )
  return correo_correcto


def validar_materia_texto(valor: str) -> str:
  if not isinstance(valor, str):
    raise ValueError("El campo 'materia' debe ser una cadena de texto.")
  materia_limpia = " ".join(valor.strip().split())
  if not materia_limpia:
    raise ValueError("El campo 'materia' no puede estar vacío.")
  if SEPARADOR_CAMPOS in materia_limpia:
    raise ValueError(
        f"El campo 'materia' no puede contener '{SEPARADOR_CAMPOS}'."
    )
  return materia_limpia


class Persona:

  def __init__(self, cedula: str, nombre: str, correo: str):
    self.cedula = self._validar_cedula(cedula)
    self.nombre = self._validar_nombre(nombre)
    self.correo = self._validar_correo(correo)

  def _validar_cedula(self, valor: str) -> str:
    return normalizar_cedula_v(valor)

  def _validar_nombre(self, valor: str) -> str:
    return validar_texto_coherente(valor, "nombre", min_letras=2)

  def _validar_correo(self, valor: str) -> str:
    return validar_correo_texto(valor)


class Alumno(Persona):

  def __init__(
      self,
      cedula: str,
      nombre: str,
      correo: str,
      tipo_programa: str = PROGRAMA_POR_DEFECTO,
      notas=None,
      notas_registradas: int | None = None,
  ):
    super().__init__(cedula, nombre, correo)
    self.tipo_programa = self._validar_tipo_programa(tipo_programa)
    self.notas: list[int | float] = (
        self._validar_notas(notas)
        if notas is not None
        else [NOTA_INICIAL for _ in range(CANTIDAD_NOTAS_BASE)]
    )
    if notas_registradas is None:
      self.notas_registradas = sum(1 for n in self.notas if n > NOTA_INICIAL)
    else:
      self.notas_registradas = max(0, min(CANTIDAD_NOTAS_BASE, notas_registradas))

  def _validar_tipo_programa(self, valor: str) -> str:
    if not isinstance(valor, str):
      raise ValueError("El tipo de programa debe ser texto.")
    programa_correcto = valor.strip().capitalize()
    if programa_correcto not in PROGRAMAS_PERMITIDOS:
      raise ValueError(
          f"Programa inválido '{valor}'. Solo se permite:"
          f" {', '.join(PROGRAMAS_PERMITIDOS)}."
      )
    return programa_correcto

  def _validar_notas(self, notas: list) -> list[int | float]:
    if not isinstance(notas, list):
      raise ValueError("Las notas deben ser una lista.")
    notas_validadas: list[int | float] = []
    for n in notas:
      if isinstance(n, bool) or not isinstance(n, (int, float)):
        raise ValueError("Cada nota debe ser un número.")
      if n < NOTA_MINIMA or n > NOTA_MAXIMA:
        raise ValueError(
            f"La nota '{n}' está fuera de rango. Debe estar entre"
            f" {NOTA_MINIMA} y {NOTA_MAXIMA}."
        )
      notas_validadas.append(_normalizar_numero_nota(n))
    while len(notas_validadas) < CANTIDAD_NOTAS_BASE:
      notas_validadas.append(NOTA_INICIAL)
    return notas_validadas[:CANTIDAD_NOTAS_BASE]

  def actualizar_nota(self, indice: int, nueva_nota: int | float):
    if not isinstance(self.notas, list) or not self.notas:
      self.notas = [NOTA_INICIAL for _ in range(CANTIDAD_NOTAS_BASE)]
    if indice < 0 or indice >= len(self.notas):
      raise IndexError("Índice de nota fuera de rango.")
    nota_validada = self._validar_notas([nueva_nota])[0]
    self.notas[indice] = nota_validada

  def calcular_promedio(self) -> float:
    if not self.notas:
      return 0.0
    return sum(self.notas) / len(self.notas)


class Profesor(Persona):

  def __init__(
      self,
      cedula: str,
      nombre: str,
      correo: str,
      especialidad: str,
      materia: str,
  ):
    super().__init__(cedula, nombre, correo)
    self.especialidad = self._validar_especialidad(especialidad)
    self.materia = self._validar_materia(materia)

  def _validar_especialidad(self, valor: str) -> str:
    if not isinstance(valor, str):
      raise ValueError("La especialidad debe ser un texto.")
    limpio = valor.strip()
    for esp in ESPECIALIDADES_PERMITIDAS:
      if limpio.lower() == esp.lower():
        return esp
    raise ValueError(
        "Especialidad inválida. Elija una opción válida:"
        f" {', '.join(ESPECIALIDADES_PERMITIDAS)}."
    )

  def _validar_materia(self, valor: str) -> str:
    return validar_materia_texto(valor)


class ProgramaAcademico(ABC):

  def __init__(self, codigo: str, nombre: str, duracion_horas: int):
    self.codigo = codigo
    self.nombre = nombre
    self.duracion_horas = duracion_horas

  @abstractmethod
  def evaluar_aprobacion(self, alumno: Alumno) -> bool:
    pass


class Curso(ProgramaAcademico):

  def evaluar_aprobacion(self, alumno: Alumno) -> bool:
    if alumno.notas_registradas < CANTIDAD_NOTAS_BASE:
      return False
    promedio = sum(alumno.notas) / len(alumno.notas)
    return promedio >= NOTA_MINIMA_CURSO


class Diplomado(ProgramaAcademico):

  def evaluar_aprobacion(self, alumno: Alumno) -> bool:
    if alumno.notas_registradas < CANTIDAD_NOTAS_BASE:
      return False
    promedio = sum(alumno.notas) / len(alumno.notas)
    return promedio >= NOTA_MINIMA_DIPLOMADO


class Bootcamp(ProgramaAcademico):

  def evaluar_aprobacion(self, alumno: Alumno) -> bool:
    if alumno.notas_registradas < CANTIDAD_NOTAS_BASE:
      return False
    for nota in alumno.notas:
      if nota < NOTA_MINIMA_BOOTCAMP:
        return False
    return True


PROGRAMAS_EVALUADORES = {
    "Curso": Curso("CUR-01", "Curso General", 40),
    "Diplomado": Diplomado("DIP-01", "Diplomado Especializado", 120),
    "Bootcamp": Bootcamp("BTC-01", "Bootcamp Intensivo", 160),
}


def evaluar_alumno_programa(alumno: Alumno) -> bool:
  evaluador = PROGRAMAS_EVALUADORES.get(alumno.tipo_programa)
  if evaluador is None:
    return False
  return evaluador.evaluar_aprobacion(alumno)


class PilaHistorial:

  def __init__(self):
    self._elementos = deque()

  def apilar(self, registro):
    self._elementos.append(registro)

  def desapilar(self):
    if self.esta_vacia():
      return None
    return self._elementos.pop()

  def ver_tope(self):
    if self.esta_vacia():
      return None
    return self._elementos[-1]

  def esta_vacia(self) -> bool:
    return len(self._elementos) == 0


class ColaSolicitudes:

  def __init__(self):
    self._elementos = deque()

  def encolar(self, item):
    self._elementos.append(item)

  def desencolar(self):
    if self.esta_vacia():
      return None
    return self._elementos.popleft()

  def ver_frente(self):
    if self.esta_vacia():
      return None
    return self._elementos[0]

  def listar_todos(self) -> list:
    return list(self._elementos)

  def limpiar(self):
    self._elementos.clear()

  def esta_vacia(self) -> bool:
    return len(self._elementos) == 0


def guardar_alumnos(alumnos: list, ruta_archivo: str = ARCHIVO_ALUMNOS):
  global _MTIME_ALUMNOS
  lineas = []
  for alumno in alumnos:
    notas_texto = SEPARADOR_NOTAS.join(str(n) for n in alumno.notas)
    linea = SEPARADOR_CAMPOS.join([
        alumno.cedula,
        alumno.nombre,
        alumno.correo,
        alumno.tipo_programa,
        notas_texto,
        str(alumno.notas_registradas),
    ])
    lineas.append(linea)
  contenido = ("\n".join(lineas) + "\n") if lineas else ""
  _escribir_atomico_texto(ruta_archivo, contenido)
  if ruta_archivo == ARCHIVO_ALUMNOS:
    _MTIME_ALUMNOS = _obtener_mtime_ns(ruta_archivo)


def cargar_alumnos(ruta_archivo: str = ARCHIVO_ALUMNOS) -> list:
  alumnos = []
  if not os.path.exists(ruta_archivo):
    return alumnos

  with open(ruta_archivo, "r", encoding="utf-8") as archivo:
    for linea in archivo:
      linea = linea.strip()
      if not linea:
        continue
      partes = linea.split(SEPARADOR_CAMPOS)
      if len(partes) < 5:
        continue
      cedula = partes[0]
      nombre = partes[1]
      correo = partes[2]
      tipo_programa = partes[3]
      notas_raw = partes[4:7] if len(partes) >= 7 else partes[4:]
      conteo_raw = partes[7] if len(partes) >= 8 else None

      notas = []
      for item in notas_raw:
        for valor in str(item).split(SEPARADOR_NOTAS):
          valor = valor.strip()
          if valor:
            notas.append(float(valor) if "." in valor else int(valor))
      notas = notas[:CANTIDAD_NOTAS_BASE]

      registradas = None
      if conteo_raw is not None and conteo_raw.strip().isdigit():
        registradas = int(conteo_raw.strip())

      try:
        alumnos.append(
            Alumno(cedula, nombre, correo, tipo_programa, notas, registradas)
        )
      except ValueError:
        continue
  return alumnos


def guardar_profesores(profesores: list, ruta_archivo: str = ARCHIVO_PROFESORES):
  global _MTIME_PROFESORES
  lineas = []
  for prof in profesores:
    linea = SEPARADOR_CAMPOS.join([
        prof.cedula,
        prof.nombre,
        prof.correo,
        prof.especialidad,
        prof.materia,
    ])
    lineas.append(linea)
  contenido = ("\n".join(lineas) + "\n") if lineas else ""
  _escribir_atomico_texto(ruta_archivo, contenido)
  if ruta_archivo == ARCHIVO_PROFESORES:
    _MTIME_PROFESORES = _obtener_mtime_ns(ruta_archivo)


def cargar_profesores(ruta_archivo: str = ARCHIVO_PROFESORES) -> list:
  profesores = []
  if not os.path.exists(ruta_archivo):
    return profesores

  with open(ruta_archivo, "r", encoding="utf-8") as archivo:
    for linea in archivo:
      linea = linea.strip()
      if not linea:
        continue
      partes = linea.split(SEPARADOR_CAMPOS)
      if len(partes) < 5:
        continue
      cedula, nombre, correo, especialidad, materia = partes[:5]
      try:
        profesores.append(
            Profesor(cedula, nombre, correo, especialidad, materia)
        )
      except ValueError:
        continue
  return profesores


def sincronizar_estado_archivos(
    alumnos: list, profesores: list, forzar: bool = False
) -> bool:
  global _MTIME_ALUMNOS, _MTIME_PROFESORES
  recargado = False

  mtime_a = _obtener_mtime_ns(ARCHIVO_ALUMNOS)
  if forzar or (mtime_a is not None and mtime_a != _MTIME_ALUMNOS):
    alumnos[:] = cargar_alumnos(ARCHIVO_ALUMNOS)
    _MTIME_ALUMNOS = mtime_a
    recargado = True

  mtime_p = _obtener_mtime_ns(ARCHIVO_PROFESORES)
  if forzar or (mtime_p is not None and mtime_p != _MTIME_PROFESORES):
    profesores[:] = cargar_profesores(ARCHIVO_PROFESORES)
    _MTIME_PROFESORES = mtime_p
    recargado = True

  return recargado


def validar_cedula_unica(cedula: str, alumnos: list, profesores: list):
  cedula_correcta = normalizar_cedula_v(cedula)
  for a in alumnos:
    if a.cedula == cedula_correcta:
      raise ValueError(
          f"Error: Ya existe un alumno registrado con la cédula"
          f" '{cedula_correcta}' ({a.nombre})."
      )
  for p in profesores:
    if p.cedula == cedula_correcta:
      raise ValueError(
          f"Error: Ya existe un profesor registrado con la cédula"
          f" '{cedula_correcta}' ({p.nombre})."
      )


def _pedir_cedula_unica(alumnos: list, profesores: list) -> str:
  while True:
    cedula = input("Cédula: ").strip()
    try:
      validar_cedula_unica(cedula, alumnos, profesores)
      return normalizar_cedula_v(cedula)
    except ValueError as err:
      print(err)


def _pedir_nombre() -> str:
  while True:
    nombre = input("Nombre: ").strip()
    try:
      return validar_texto_coherente(nombre, "nombre", min_letras=2)
    except ValueError as err:
      print(err)


def _pedir_correo() -> str:
  while True:
    correo = input("Correo: ").strip()
    try:
      return validar_correo_texto(correo)
    except ValueError as err:
      print(err)


def _pedir_materia() -> str:
  while True:
    materia = input("Materia: ").strip()
    try:
      return validar_materia_texto(materia)
    except ValueError as err:
      print(err)


def seleccionar_tipo_programa() -> str:
  opciones = {
      "1": "Curso",
      "2": "Diplomado",
      "3": "Bootcamp",
  }
  while True:
    print("Seleccione el tipo de programa:")
    print("  1. Curso")
    print("  2. Diplomado")
    print("  3. Bootcamp")
    eleccion = input("Opción (1, 2 o 3): ").strip()
    if eleccion in opciones:
      return opciones[eleccion]
    print(
        "Error: Solo debe ingresar el número 1, 2 o 3 (sin letras ni"
        " caracteres)."
    )


def seleccionar_especialidad() -> str:
  opciones = {
      "1": "Ingeniero",
      "2": "Licenciado",
      "3": "TSU",
  }
  while True:
    print("Seleccione la especialidad:")
    print("  1. Ingeniero")
    print("  2. Licenciado")
    print("  3. TSU")
    eleccion = input("Opción (1 a 3): ").strip()
    if eleccion in opciones:
      return opciones[eleccion]
    print(
        "Error: Solo debe ingresar un número del 1 al 3 (sin letras, signos ni"
        " otros números)."
    )


def pedir_una_nota(numero_nota: int) -> int | float:
  while True:
    try:
      val = float(
          input(
              f"Ingrese nota #{numero_nota} de {CANTIDAD_NOTAS_BASE}"
              f" ({NOTA_MINIMA}-{NOTA_MAXIMA}): "
          )
      )
      if val < NOTA_MINIMA or val > NOTA_MAXIMA:
        print(
            f"Error: La nota debe estar entre {NOTA_MINIMA} y {NOTA_MAXIMA}"
            " (sin negativos ni mayor a 20)."
        )
        continue
      return _normalizar_numero_nota(val)
    except ValueError:
      print("Ingrese un número válido.")


def registrar_alumno(alumnos: list, profesores: list):
  sincronizar_estado_archivos(alumnos, profesores)
  cedula = _pedir_cedula_unica(alumnos, profesores)
  nombre = _pedir_nombre()
  correo = _pedir_correo()
  tipo = seleccionar_tipo_programa()

  nuevo_alumno = Alumno(cedula, nombre, correo, tipo)
  alumnos.append(nuevo_alumno)
  guardar_alumnos(alumnos)
  print(f"Alumno registrado y guardado en '{ARCHIVO_ALUMNOS}'.")


def registrar_profesor(alumnos: list, profesores: list):
  sincronizar_estado_archivos(alumnos, profesores)
  cedula = _pedir_cedula_unica(alumnos, profesores)
  nombre = _pedir_nombre()
  correo = _pedir_correo()
  especialidad = seleccionar_especialidad()
  materia = _pedir_materia()

  nuevo_profesor = Profesor(cedula, nombre, correo, especialidad, materia)
  profesores.append(nuevo_profesor)
  guardar_profesores(profesores)
  print(f"Profesor registrado y guardado en '{ARCHIVO_PROFESORES}'.")


def _buscar_alumno_por_cedula(alumnos: list, cedula_raw: str) -> Alumno | None:
  cedula_normalizada = normalizar_cedula_v(cedula_raw)
  for alumno in alumnos:
    if alumno.cedula == cedula_normalizada:
      return alumno
  return None


def registrar_notas_alumno(
    alumnos: list, pila_notas: PilaHistorial, profesores: list | None = None
):
  if profesores is not None:
    sincronizar_estado_archivos(alumnos, profesores)
  if not alumnos:
    print("\nNo hay alumnos registrados (0).")
    return

  print(f"\nAlumnos registrados: {len(alumnos)}")

  while True:
    cedula_input = input(
        "Ingrese la cédula del alumno (Ejemplo: V-12345678): "
    ).strip()
    try:
      alumno = _buscar_alumno_por_cedula(alumnos, cedula_input)
    except ValueError as err:
      print(err)
      continue

    if alumno is None:
      print("No se encontró ningún alumno con esa cédula.")
      continue
    break

  if not alumno.notas:
    alumno.notas = [NOTA_INICIAL for _ in range(CANTIDAD_NOTAS_BASE)]

  if alumno.notas_registradas >= CANTIDAD_NOTAS_BASE:
    print(
        f"\nEl alumno {alumno.nombre} ({alumno.cedula}) ya tiene sus"
        f" {CANTIDAD_NOTAS_BASE} notas completas: {alumno.notas}"
    )
    return

  pos = alumno.notas_registradas
  nota_anterior = alumno.notas[pos]
  nueva_nota = pedir_una_nota(pos + 1)

  alumno.actualizar_nota(pos, nueva_nota)
  alumno.notas_registradas = pos + 1
  guardar_alumnos(alumnos)

  pila_notas.apilar({
      "cedula": alumno.cedula,
      "indice": pos,
      "nota_anterior": nota_anterior,
      "conteo_anterior": pos,
      "nota_nueva": alumno.notas[pos],
  })

  print(
      f"Nota #{pos + 1} guardada para {alumno.nombre}"
      f" ({alumno.cedula}): {alumno.notas[pos]} | Notas: {alumno.notas}"
  )
  if alumno.notas_registradas < CANTIDAD_NOTAS_BASE:
    faltantes = CANTIDAD_NOTAS_BASE - alumno.notas_registradas
    print(
        f"Faltan {faltantes} nota(s). Vuelva a la opción 3 con la cédula"
        f" {alumno.cedula} para registrar la nota #{alumno.notas_registradas + 1}."
    )
  else:
    estado = "APROBADO" if evaluar_alumno_programa(alumno) else "REPROBADO"
    print(
        f"¡3 notas completadas! Promedio: {alumno.calcular_promedio():.2f}"
        f" ({estado})"
    )


def deshacer_ultimo_registro_nota(
    pila_notas: PilaHistorial,
    alumnos: list | None = None,
    profesores: list | None = None,
):
  if alumnos is not None and profesores is not None:
    sincronizar_estado_archivos(alumnos, profesores)

  ultimo = pila_notas.desapilar()
  if not ultimo:
    print(
        "\nNo hay registros individuales de notas para deshacer en esta sesión"
        " (use la opción 3 primero para registrar o modificar una nota)."
    )
    return

  cedula = ultimo["cedula"]
  indice = ultimo["indice"]
  nota_anterior = ultimo["nota_anterior"]
  conteo_anterior = ultimo.get("conteo_anterior", indice)

  alumno = None
  if alumnos is not None:
    for a in alumnos:
      if a.cedula == cedula:
        alumno = a
        break

  if alumno is None:
    print(f"\nNo se encontró el alumno {cedula} para revertir la nota.")
    return

  if 0 <= indice < len(alumno.notas):
    alumno.actualizar_nota(indice, nota_anterior)
  alumno.notas_registradas = conteo_anterior

  guardar_alumnos(alumnos)

  print(
      f"\nSe deshizo la nota #{indice + 1} de {alumno.nombre}"
      f" (C.I: {alumno.cedula})."
  )
  print(f"Notas actuales: {alumno.notas}")


def _formatear_promedio_reporte(promedio: float) -> str:
  return f"{promedio:.1f}"


def _construir_reporte_certificados(graduandos: list) -> str:
  lineas_reporte = [
      "=" * 60,
      " REPORTE DE CERTIFICADOS PENDIENTES",
      "=" * 60,
      f"Total de Graduandos Registrados en cola: {len(graduandos)}",
      "",
  ]

  if not graduandos:
    lineas_reporte.append("No hay graduandos aprobados en cola.")
    lineas_reporte.append("")
  else:
    for idx, g in enumerate(graduandos, start=1):
      lineas_reporte.append(f"{idx}. [{g['cedula']}] {g['nombre']}")
      lineas_reporte.append(f"   - Programa: {g['programa']}")
      lineas_reporte.append(f"   - Promedio Final: {g['promedio']}")
      lineas_reporte.append(f"   - Estatus: {g['estatus']}")
      lineas_reporte.append("")

  lineas_reporte.append("=" * 60)
  lineas_reporte.append("* Fin del reporte - Generado por SGA-DO *")
  return "\n".join(lineas_reporte)


def generar_cola_certificados(
    cola_certificados: ColaSolicitudes,
    alumnos: list,
    profesores: list,
    ruta_archivo_alumnos: str = ARCHIVO_ALUMNOS,
    ruta_archivo_certificados: str = ARCHIVO_CERTIFICADOS,
):
  sincronizar_estado_archivos(alumnos, profesores)
  print("\n*************************************************")
  print("--- Generar cola de Certificados ---")
  print("1. Analizar alumnos aprobados y exportar certificados ")
  print("2. Ver cola actual de certificados")
  sub = input("Seleccione (1-2): ").strip()
  print("**************************************************")

  if sub == "1":
    alumnos_archivo = cargar_alumnos(ruta_archivo_alumnos)
    if not alumnos_archivo:
      print(
          f"\nNo hay alumnos registrados en '{ruta_archivo_alumnos}' para"
          " evaluar."
      )
      return

    cola_certificados.limpiar()
    cola_exportar = ColaSolicitudes()

    for alumno in alumnos_archivo:
      if evaluar_alumno_programa(alumno):
        promedio = alumno.calcular_promedio()
        datos_graduando = {
            "cedula": alumno.cedula,
            "nombre": alumno.nombre,
            "programa": alumno.tipo_programa,
            "promedio": _formatear_promedio_reporte(promedio),
            "estatus": "APROBADO",
        }
        cola_certificados.encolar(datos_graduando)
        cola_exportar.encolar(datos_graduando)

    graduandos = []
    while not cola_exportar.esta_vacia():
      item = cola_exportar.desencolar()
      if item is not None:
        graduandos.append(item)

    texto_reporte = _construir_reporte_certificados(graduandos)
    print("\n" + texto_reporte)
    _escribir_atomico_texto(ruta_archivo_certificados, texto_reporte + "\n")

    print(
        f"\nReporte guardado en '{ruta_archivo_certificados}' en orden de la"
        " Solicitud."
    )

  elif sub == "2":
    elementos = cola_certificados.listar_todos()
    print("\n" + _construir_reporte_certificados(elementos))

  else:
    print("Opción inválida.")


def _formatear_promedio(promedio: float) -> str:
  return str(int(promedio)) if promedio.is_integer() else f"{promedio:.2f}"


def _pedir_opcion_post_listado() -> str:
  while True:
    print("\n¿Qué desea hacer ahora?")
    print("1. Volver al menú")
    print("2. Salir")
    eleccion = input("Seleccione (1 o 2): ").strip()
    if eleccion in ("1", "2"):
      return eleccion
    print(
        "Error: Solo puede ingresar el número 1 o 2 (sin letras, signos ni"
        " otros números)."
    )


def mostrar_reporte_general(alumnos: list, profesores: list):
  sincronizar_estado_archivos(alumnos, profesores)
  print("\n============================================================")
  print("ALUMNOS REGISTRADOS")
  print("============================================================")
  if not alumnos:
    print("No hay alumnos registrados.")
    print("============================================================")
  else:
    for idx, a in enumerate(alumnos, start=1):
      promedio = a.calcular_promedio()
      if a.notas_registradas < CANTIDAD_NOTAS_BASE:
        estado = f"Incompleto ({a.notas_registradas}/{CANTIDAD_NOTAS_BASE})"
      else:
        estado = "Aprobo" if evaluar_alumno_programa(a) else "Reprobo"
      prom_texto = _formatear_promedio(promedio)
      notas_texto = ", ".join(str(n) for n in a.notas)

      print("====================================")
      print(f"Alumno: alumno numero {idx} - {a.nombre} (C.I: {a.cedula})")
      print(f"Correo: {a.correo}")
      print(f"Notas: {notas_texto} | Promedio: {prom_texto} ({estado})")
      print(f"Curso: {a.tipo_programa}")
      print("============================================================")

  print("\n============================================================")
  print("PROFESORES REGISTRADOS")
  print("============================================================")
  if not profesores:
    print("No hay profesores registrados.")
    print("============================================================")
  else:
    for idx, p in enumerate(profesores, start=1):
      print("====================================")
      print(f"Profesor: profesor numero {idx} - {p.nombre} (C.I: {p.cedula})")
      print(f"Correo: {p.correo}")
      print(f"Especialidad: {p.especialidad}")
      print(f"Materia: {p.materia}")
      print("============================================================")


def menu_principal():
  alumnos: list = []
  profesores: list = []
  sincronizar_estado_archivos(alumnos, profesores, forzar=True)
  pila_notas = PilaHistorial()
  cola_certificados = ColaSolicitudes()

  while True:
    sincronizar_estado_archivos(alumnos, profesores)
    print("\n============================================")
    print("    SGA-DO: SISTEMA DIPLOMADOSONLINE")
    print("============================================")
    print("1. Registrar Alumno")
    print("2. Registrar Profesor")
    print("3. Registrar Notas a un Alumno")
    print("4. Deshacer Último Registro de Nota")
    print("5. Generar Cola de Certificados")
    print("6. Mostrar Reporte General")
    print("7. Salir")
    print("============================================")

    opcion = input("Seleccione una opción (1-7): ").strip()

    if opcion == "1":
      registrar_alumno(alumnos, profesores)

    elif opcion == "2":
      registrar_profesor(alumnos, profesores)

    elif opcion == "3":
      registrar_notas_alumno(alumnos, pila_notas, profesores)

    elif opcion == "4":
      deshacer_ultimo_registro_nota(pila_notas, alumnos, profesores)

    elif opcion == "5":
      generar_cola_certificados(cola_certificados, alumnos, profesores)
      accion_post = _pedir_opcion_post_listado()
      if accion_post == "2":
        guardar_alumnos(alumnos)
        guardar_profesores(profesores)
        print("Datos correctamente guardados.")
        break

    elif opcion == "6":
      mostrar_reporte_general(alumnos, profesores)
      accion_post = _pedir_opcion_post_listado()
      if accion_post == "2":
        guardar_alumnos(alumnos)
        guardar_profesores(profesores)
        print("Datos correctamente guardados.")
        break

    elif opcion == "7":
      guardar_alumnos(alumnos)
      guardar_profesores(profesores)
      print("Datos guardados correctamente.")
      break

    else:
      print("Opción no válida. Seleccione una opción del 1 al 7.")


if __name__ == "__main__":
  menu_principal()
