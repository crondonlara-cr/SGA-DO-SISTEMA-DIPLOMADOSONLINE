from abc import ABC, abstractmethod
from collections import deque
import os
import tempfile

CEDULA_MINIMA, CEDULA_MAXIMA, PREFIJO_CEDULA = 1, 40_000_000, "V-"
CANTIDAD_NOTAS_BASE, NOTA_INICIAL, NOTA_MINIMA, NOTA_MAXIMA = 3, 0, 0, 20
NOTA_MINIMA_CURSO, NOTA_MINIMA_DIPLOMADO, NOTA_MINIMA_BOOTCAMP = 10, 14, 14
PROGRAMAS_PERMITIDOS = ("Curso", "Diplomado", "Bootcamp")
PROGRAMA_POR_DEFECTO = "Curso"
ESPECIALIDADES_PERMITIDAS = ("Ingeniero", "Licenciado", "TSU")
DOMINIOS_CORREO_VALIDOS = ("gmail.com", "hotmail.com", "outlook.com")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_ALUMNOS = os.path.join(BASE_DIR, "alumnos.txt")
ARCHIVO_PROFESORES = os.path.join(BASE_DIR, "profesores.txt")
ARCHIVO_CERTIFICADOS = os.path.join(BASE_DIR, "certificados_pendientes.txt")
SEPARADOR_CAMPOS = SEPARADOR_NOTAS = ","

_MTIMES: dict[str, int | None] = {ARCHIVO_ALUMNOS: None, ARCHIVO_PROFESORES: None}


def _norm_nota(valor: float) -> int | float:
  return int(valor) if float(valor).is_integer() else float(valor)


def _mtime_ns(ruta: str) -> int | None:
  try:
    return os.stat(ruta).st_mtime_ns
  except OSError:
    return None


def _escribir_atomico_texto(ruta: str, contenido: str) -> None:
  directorio = os.path.dirname(os.path.abspath(ruta)) or "."
  os.makedirs(directorio, exist_ok=True)
  fd, tmp = tempfile.mkstemp(prefix=".tmp_", suffix=".txt", dir=directorio)
  try:
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
      f.write(contenido)
      f.flush()
      os.fsync(f.fileno())
    os.replace(tmp, ruta)
    dfd = os.open(directorio, os.O_RDONLY)
    try:
      os.fsync(dfd)
    finally:
      os.close(dfd)
  except Exception:
    if os.path.exists(tmp):
      try:
        os.remove(tmp)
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
    raise ValueError("La cédula solo debe contener números positivos.")
  num = int(texto)
  if not (CEDULA_MINIMA <= num <= CEDULA_MAXIMA):
    raise ValueError(f"La cédula debe estar entre {CEDULA_MINIMA} y {CEDULA_MAXIMA}.")
  return f"{PREFIJO_CEDULA}{num}"


def validar_texto_coherente(valor: str, campo: str, min_letras: int = 2) -> str:
  if not isinstance(valor, str):
    raise ValueError(f"El campo '{campo}' debe ser una cadena de texto.")
  limpio = " ".join(valor.strip().split())
  if not limpio or any(not (c.isalpha() or c.isspace()) for c in limpio):
    raise ValueError(f"El campo '{campo}' solo debe contener letras y espacios.")
  if sum(c.isalpha() for c in limpio) < min_letras:
    raise ValueError(f"El campo '{campo}' debe tener al menos {min_letras} letras.")
  return limpio


def validar_correo_texto(valor: str) -> str:
  if not isinstance(valor, str):
    raise ValueError("El correo debe ser una cadena de texto.")
  correo = valor.strip().lower()
  if not correo or any(c.isspace() for c in correo) or correo.count("@") != 1:
    raise ValueError("Correo inválido.")
  usuario, dominio = correo.split("@")
  if not usuario or dominio not in DOMINIOS_CORREO_VALIDOS:
    raise ValueError(f"Use un dominio válido ({', '.join(DOMINIOS_CORREO_VALIDOS)}).")
  return correo


def validar_materia_texto(valor: str) -> str:
  if not isinstance(valor, str):
    raise ValueError("El campo 'materia' debe ser una cadena de texto.")
  limpia = " ".join(valor.strip().split())
  if not limpia or SEPARADOR_CAMPOS in limpia:
    raise ValueError("Materia inválida.")
  return limpia


class Persona:

  def __init__(self, cedula: str, nombre: str, correo: str):
    self.cedula = normalizar_cedula_v(cedula)
    self.nombre = validar_texto_coherente(nombre, "nombre", min_letras=2)
    self.correo = validar_correo_texto(correo)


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
    prog = tipo_programa.strip().capitalize() if isinstance(tipo_programa, str) else ""
    if prog not in PROGRAMAS_PERMITIDOS:
      raise ValueError(f"Programa inválido '{tipo_programa}'.")
    self.tipo_programa = prog
    self.notas = (
        self._validar_notas(notas)
        if notas is not None
        else [NOTA_INICIAL] * CANTIDAD_NOTAS_BASE
    )
    self.notas_registradas = (
        sum(1 for n in self.notas if n > NOTA_INICIAL)
        if notas_registradas is None
        else max(0, min(CANTIDAD_NOTAS_BASE, notas_registradas))
    )

  def _validar_notas(self, notas: list) -> list[int | float]:
    if not isinstance(notas, list):
      raise ValueError("Las notas deben ser una lista.")
    validadas: list[int | float] = []
    for n in notas:
      if isinstance(n, bool) or not isinstance(n, (int, float)):
        raise ValueError("Cada nota debe ser un número.")
      if not (NOTA_MINIMA <= n <= NOTA_MAXIMA):
        raise ValueError(f"La nota '{n}' está fuera de rango.")
      validadas.append(_norm_nota(n))
    validadas.extend([NOTA_INICIAL] * max(0, CANTIDAD_NOTAS_BASE - len(validadas)))
    return validadas[:CANTIDAD_NOTAS_BASE]

  def actualizar_nota(self, indice: int, nueva_nota: int | float):
    if not self.notas:
      self.notas = [NOTA_INICIAL] * CANTIDAD_NOTAS_BASE
    if not (0 <= indice < len(self.notas)):
      raise IndexError("Índice de nota fuera de rango.")
    self.notas[indice] = self._validar_notas([nueva_nota])[0]

  def calcular_promedio(self) -> float:
    return sum(self.notas) / len(self.notas) if self.notas else 0.0


class Profesor(Persona):

  def __init__(self, cedula: str, nombre: str, correo: str, especialidad: str, materia: str):
    super().__init__(cedula, nombre, correo)
    limpio = especialidad.strip() if isinstance(especialidad, str) else ""
    esp = next((e for e in ESPECIALIDADES_PERMITIDAS if e.lower() == limpio.lower()), None)
    if esp is None:
      raise ValueError("Especialidad inválida.")
    self.especialidad = esp
    self.materia = validar_materia_texto(materia)


class ProgramaAcademico(ABC):

  def __init__(self, codigo: str, nombre: str, duracion_horas: int):
    self.codigo, self.nombre, self.duracion_horas = codigo, nombre, duracion_horas

  @abstractmethod
  def evaluar_aprobacion(self, alumno: Alumno) -> bool:
    pass


class _ProgramaPromedio(ProgramaAcademico):

  def __init__(self, codigo: str, nombre: str, duracion_horas: int, minimo: float):
    super().__init__(codigo, nombre, duracion_horas)
    self.minimo = minimo

  def evaluar_aprobacion(self, alumno: Alumno) -> bool:
    return alumno.notas_registradas >= CANTIDAD_NOTAS_BASE and alumno.calcular_promedio() >= self.minimo


class Bootcamp(ProgramaAcademico):

  def evaluar_aprobacion(self, alumno: Alumno) -> bool:
    return alumno.notas_registradas >= CANTIDAD_NOTAS_BASE and all(
        n >= NOTA_MINIMA_BOOTCAMP for n in alumno.notas
    )


PROGRAMAS_EVALUADORES: dict[str, ProgramaAcademico] = {
    "Curso": _ProgramaPromedio("CUR-01", "Curso General", 40, NOTA_MINIMA_CURSO),
    "Diplomado": _ProgramaPromedio("DIP-01", "Diplomado Especializado", 120, NOTA_MINIMA_DIPLOMADO),
    "Bootcamp": Bootcamp("BTC-01", "Bootcamp Intensivo", 160),
}


def evaluar_alumno_programa(alumno: Alumno) -> bool:
  ev = PROGRAMAS_EVALUADORES.get(alumno.tipo_programa)
  return ev.evaluar_aprobacion(alumno) if ev else False


class _EstructuraLineal:

  def __init__(self):
    self._elementos = deque()

  def esta_vacia(self) -> bool:
    return not self._elementos


class PilaHistorial(_EstructuraLineal):

  def apilar(self, registro):
    self._elementos.append(registro)

  def desapilar(self):
    return self._elementos.pop() if self._elementos else None

  def ver_tope(self):
    return self._elementos[-1] if self._elementos else None


class ColaSolicitudes(_EstructuraLineal):

  def encolar(self, item):
    self._elementos.append(item)

  def desencolar(self):
    return self._elementos.popleft() if self._elementos else None

  def ver_frente(self):
    return self._elementos[0] if self._elementos else None

  def listar_todos(self) -> list:
    return list(self._elementos)

  def limpiar(self):
    self._elementos.clear()


def _guardar_registros(ruta: str, lineas: list[str]) -> None:
  contenido = ("\n".join(lineas) + "\n") if lineas else ""
  _escribir_atomico_texto(ruta, contenido)
  if ruta in _MTIMES:
    _MTIMES[ruta] = _mtime_ns(ruta)


def guardar_alumnos(alumnos: list, ruta_archivo: str = ARCHIVO_ALUMNOS):
  lineas = [
      SEPARADOR_CAMPOS.join([
          a.cedula,
          a.nombre,
          a.correo,
          a.tipo_programa,
          SEPARADOR_NOTAS.join(str(n) for n in a.notas),
          str(a.notas_registradas),
      ])
      for a in alumnos
  ]
  _guardar_registros(ruta_archivo, lineas)


def cargar_alumnos(ruta_archivo: str = ARCHIVO_ALUMNOS) -> list:
  if not os.path.exists(ruta_archivo):
    return []
  alumnos = []
  with open(ruta_archivo, "r", encoding="utf-8") as f:
    for linea in f:
      partes = linea.strip().split(SEPARADOR_CAMPOS)
      if len(partes) < 5:
        continue
      notas = [
          float(v) if "." in v else int(v)
          for item in (partes[4:7] if len(partes) >= 7 else partes[4:])
          for v in (x.strip() for x in str(item).split(SEPARADOR_NOTAS))
          if v
      ][:CANTIDAD_NOTAS_BASE]
      conteo_raw = partes[7].strip() if len(partes) >= 8 else ""
      registradas = int(conteo_raw) if conteo_raw.isdigit() else None
      try:
        alumnos.append(Alumno(partes[0], partes[1], partes[2], partes[3], notas, registradas))
      except ValueError:
        continue
  return alumnos


def guardar_profesores(profesores: list, ruta_archivo: str = ARCHIVO_PROFESORES):
  lineas = [
      SEPARADOR_CAMPOS.join([p.cedula, p.nombre, p.correo, p.especialidad, p.materia])
      for p in profesores
  ]
  _guardar_registros(ruta_archivo, lineas)


def cargar_profesores(ruta_archivo: str = ARCHIVO_PROFESORES) -> list:
  if not os.path.exists(ruta_archivo):
    return []
  profesores = []
  with open(ruta_archivo, "r", encoding="utf-8") as f:
    for linea in f:
      partes = linea.strip().split(SEPARADOR_CAMPOS)
      if len(partes) < 5:
        continue
      try:
        profesores.append(Profesor(*partes[:5]))
      except ValueError:
        continue
  return profesores


def sincronizar_estado_archivos(alumnos: list, profesores: list, forzar: bool = False) -> bool:
  recargado = False
  for ruta, destino, cargador in (
      (ARCHIVO_ALUMNOS, alumnos, cargar_alumnos),
      (ARCHIVO_PROFESORES, profesores, cargar_profesores),
  ):
    mtime = _mtime_ns(ruta)
    if forzar or (mtime is not None and mtime != _MTIMES[ruta]):
      destino[:] = cargador(ruta)
      _MTIMES[ruta] = mtime
      recargado = True
  return recargado


def _pedir_validado(prompt: str, validador):
  while True:
    try:
      return validador(input(prompt).strip())
    except ValueError as err:
      print(err)


def _pedir_menu(titulo: str, opciones: dict[str, str]) -> str:
  while True:
    print(titulo)
    for k, v in opciones.items():
      print(f"  {k}. {v}")
    eleccion = input(f"Opción ({'/'.join(opciones)}): ").strip()
    if eleccion in opciones:
      return opciones[eleccion]
    print("Error: Opción inválida.")


def validar_cedula_unica(cedula: str, alumnos: list, profesores: list):
  norm = normalizar_cedula_v(cedula)
  for grupo, rol in ((alumnos, "alumno"), (profesores, "profesor")):
    for persona in grupo:
      if persona.cedula == norm:
        raise ValueError(f"Error: Ya existe un {rol} con cédula '{norm}' ({persona.nombre}).")


def pedir_una_nota(numero_nota: int) -> int | float:
  while True:
    try:
      val = float(input(f"Ingrese nota #{numero_nota} de {CANTIDAD_NOTAS_BASE} ({NOTA_MINIMA}-{NOTA_MAXIMA}): "))
      if NOTA_MINIMA <= val <= NOTA_MAXIMA:
        return _norm_nota(val)
      print(f"Error: La nota debe estar entre {NOTA_MINIMA} y {NOTA_MAXIMA}.")
    except ValueError:
      print("Ingrese un número válido.")


def registrar_alumno(alumnos: list, profesores: list):
  sincronizar_estado_archivos(alumnos, profesores)
  cedula = _pedir_validado("Cédula: ", lambda v: (validar_cedula_unica(v, alumnos, profesores), normalizar_cedula_v(v))[1])
  nombre = _pedir_validado("Nombre: ", lambda v: validar_texto_coherente(v, "nombre", 2))
  correo = _pedir_validado("Correo: ", validar_correo_texto)
  tipo = _pedir_menu("Seleccione el tipo de programa:", {"1": "Curso", "2": "Diplomado", "3": "Bootcamp"})
  alumnos.append(Alumno(cedula, nombre, correo, tipo))
  guardar_alumnos(alumnos)
  print(f"Alumno registrado y guardado en '{ARCHIVO_ALUMNOS}'.")


def registrar_profesor(alumnos: list, profesores: list):
  sincronizar_estado_archivos(alumnos, profesores)
  cedula = _pedir_validado("Cédula: ", lambda v: (validar_cedula_unica(v, alumnos, profesores), normalizar_cedula_v(v))[1])
  nombre = _pedir_validado("Nombre: ", lambda v: validar_texto_coherente(v, "nombre", 2))
  correo = _pedir_validado("Correo: ", validar_correo_texto)
  esp = _pedir_menu("Seleccione la especialidad:", {"1": "Ingeniero", "2": "Licenciado", "3": "TSU"})
  materia = _pedir_validado("Materia: ", validar_materia_texto)
  profesores.append(Profesor(cedula, nombre, correo, esp, materia))
  guardar_profesores(profesores)
  print(f"Profesor registrado y guardado en '{ARCHIVO_PROFESORES}'.")


def registrar_notas_alumno(alumnos: list, pila_notas: PilaHistorial, profesores: list | None = None):
  if profesores is not None:
    sincronizar_estado_archivos(alumnos, profesores)
  if not alumnos:
    print("\nNo hay alumnos registrados (0).")
    return
  print(f"\nAlumnos registrados: {len(alumnos)}")
  while True:
    try:
      norm = normalizar_cedula_v(input("Ingrese la cédula del alumno (Ejemplo: V-12345678): ").strip())
    except ValueError as err:
      print(err)
      continue
    alumno = next((a for a in alumnos if a.cedula == norm), None)
    if alumno is None:
      print("No se encontró ningún alumno con esa cédula.")
      continue
    break

  if alumno.notas_registradas >= CANTIDAD_NOTAS_BASE:
    print(f"\nEl alumno {alumno.nombre} ({alumno.cedula}) ya tiene sus {CANTIDAD_NOTAS_BASE} notas completas: {alumno.notas}")
    return

  pos = alumno.notas_registradas
  anterior = alumno.notas[pos]
  alumno.actualizar_nota(pos, pedir_una_nota(pos + 1))
  alumno.notas_registradas = pos + 1
  guardar_alumnos(alumnos)
  pila_notas.apilar({"cedula": alumno.cedula, "indice": pos, "nota_anterior": anterior, "conteo_anterior": pos, "nota_nueva": alumno.notas[pos]})
  print(f"Nota #{pos + 1} guardada para {alumno.nombre} ({alumno.cedula}): {alumno.notas[pos]} | Notas: {alumno.notas}")
  if alumno.notas_registradas < CANTIDAD_NOTAS_BASE:
    print(f"Faltan {CANTIDAD_NOTAS_BASE - alumno.notas_registradas} nota(s). Vuelva a la opción 3 con la cédula {alumno.cedula}.")
  else:
    estado = "APROBADO" if evaluar_alumno_programa(alumno) else "REPROBADO"
    print(f"¡3 notas completadas! Promedio: {alumno.calcular_promedio():.2f} ({estado})")


def deshacer_ultimo_registro_nota(pila_notas: PilaHistorial, alumnos: list | None = None, profesores: list | None = None):
  if alumnos is not None and profesores is not None:
    sincronizar_estado_archivos(alumnos, profesores)
  ultimo = pila_notas.desapilar()
  if not ultimo:
    print("\nNo hay registros individuales de notas para deshacer en esta sesión.")
    return
  alumno = next((a for a in (alumnos or []) if a.cedula == ultimo["cedula"]), None)
  if alumno is None:
    print(f"\nNo se encontró el alumno {ultimo['cedula']} para revertir la nota.")
    return
  idx = ultimo["indice"]
  if 0 <= idx < len(alumno.notas):
    alumno.actualizar_nota(idx, ultimo["nota_anterior"])
  alumno.notas_registradas = ultimo.get("conteo_anterior", idx)
  guardar_alumnos(alumnos)
  print(f"\nSe deshizo la nota #{idx + 1} de {alumno.nombre} (C.I: {alumno.cedula}).\nNotas actuales: {alumno.notas}")


def _construir_reporte_certificados(graduandos: list) -> str:
  sep = "=" * 60
  lineas = [sep, " REPORTE DE CERTIFICADOS PENDIENTES", sep, f"Total de Graduandos Registrados en cola: {len(graduandos)}", ""]
  if not graduandos:
    lineas.extend(["No hay graduandos aprobados en cola.", ""])
  else:
    for i, g in enumerate(graduandos, 1):
      lineas.extend([f"{i}. [{g['cedula']}] {g['nombre']}", f"   - Programa: {g['programa']}", f"   - Promedio Final: {g['promedio']}", f"   - Estatus: {g['estatus']}", ""])
  lineas.extend([sep, "* Fin del reporte - Generado por SGA-DO *"])
  return "\n".join(lineas)


def generar_cola_certificados(cola_certificados: ColaSolicitudes, alumnos: list, profesores: list, ruta_archivo_alumnos: str = ARCHIVO_ALUMNOS, ruta_archivo_certificados: str = ARCHIVO_CERTIFICADOS):
  sincronizar_estado_archivos(alumnos, profesores)
  print("\n*************************************************\n--- Generar cola de Certificados ---\n1. Analizar alumnos aprobados y exportar certificados \n2. Ver cola actual de certificados")
  sub = input("Seleccione (1-2): ").strip()
  print("**************************************************")
  if sub == "1":
    alumnos_archivo = cargar_alumnos(ruta_archivo_alumnos)
    if not alumnos_archivo:
      print(f"\nNo hay alumnos registrados en '{ruta_archivo_alumnos}' para evaluar.")
      return
    cola_certificados.limpiar()
    cola_exportar = ColaSolicitudes()
    for a in alumnos_archivo:
      if evaluar_alumno_programa(a):
        item = {"cedula": a.cedula, "nombre": a.nombre, "programa": a.tipo_programa, "promedio": f"{a.calcular_promedio():.1f}", "estatus": "APROBADO"}
        cola_certificados.encolar(item)
        cola_exportar.encolar(item)
    graduandos = []
    while not cola_exportar.esta_vacia():
      item = cola_exportar.desencolar()
      if item is not None:
        graduandos.append(item)
    reporte = _construir_reporte_certificados(graduandos)
    print("\n" + reporte)
    _escribir_atomico_texto(ruta_archivo_certificados, reporte + "\n")
    print(f"\nReporte guardado en '{ruta_archivo_certificados}' en orden de la Solicitud.")
  elif sub == "2":
    print("\n" + _construir_reporte_certificados(cola_certificados.listar_todos()))
  else:
    print("Opción inválida.")


def mostrar_reporte_general(alumnos: list, profesores: list):
  sincronizar_estado_archivos(alumnos, profesores)
  sep = "=" * 60
  print(f"\n{sep}\nALUMNOS REGISTRADOS\n{sep}")
  if not alumnos:
    print(f"No hay alumnos registrados.\n{sep}")
  else:
    for i, a in enumerate(alumnos, 1):
      prom = a.calcular_promedio()
      estado = f"Incompleto ({a.notas_registradas}/{CANTIDAD_NOTAS_BASE})" if a.notas_registradas < CANTIDAD_NOTAS_BASE else ("Aprobo" if evaluar_alumno_programa(a) else "Reprobo")
      prom_txt = str(int(prom)) if prom.is_integer() else f"{prom:.2f}"
      print(f"====================================\nAlumno: alumno numero {i} - {a.nombre} (C.I: {a.cedula})\nCorreo: {a.correo}\nNotas: {', '.join(str(n) for n in a.notas)} | Promedio: {prom_txt} ({estado})\nCurso: {a.tipo_programa}\n====================================")

  print(f"\n{sep}\nPROFESORES REGISTRADOS\n{sep}")
  if not profesores:
    print(f"No hay profesores registrados.\n{sep}")
  else:
    for i, p in enumerate(profesores, 1):
      print(f"====================================\nProfesor: profesor numero {i} - {p.nombre} (C.I: {p.cedula})\nCorreo: {p.correo}\nEspecialidad: {p.especialidad}\nMateria: {p.materia}\n====================================")


def _guardar_y_salir(alumnos: list, profesores: list):
  guardar_alumnos(alumnos)
  guardar_profesores(profesores)
  print("Datos guardados correctamente.")


def menu_principal():
  alumnos, profesores = [], []
  sincronizar_estado_archivos(alumnos, profesores, forzar=True)
  pila_notas, cola_certificados = PilaHistorial(), ColaSolicitudes()
  while True:
    sincronizar_estado_archivos(alumnos, profesores)
    print("\n============================================\n    SGA-DO: SISTEMA DIPLOMADOSONLINE\n============================================\n1. Registrar Alumno\n2. Registrar Profesor\n3. Registrar Notas a un Alumno\n4. Deshacer Último Registro de Nota\n5. Generar Cola de Certificados\n6. Mostrar Reporte General\n7. Salir\n============================================")
    op = input("Seleccione una opción (1-7): ").strip()
    if op == "1": registrar_alumno(alumnos, profesores)
    elif op == "2": registrar_profesor(alumnos, profesores)
    elif op == "3": registrar_notas_alumno(alumnos, pila_notas, profesores)
    elif op == "4": deshacer_ultimo_registro_nota(pila_notas, alumnos, profesores)
    elif op in ("5", "6"):
      if op == "5": generar_cola_certificados(cola_certificados, alumnos, profesores)
      else: mostrar_reporte_general(alumnos, profesores)
      while True:
        print("\n¿Qué desea hacer ahora?\n1. Volver al menú\n2. Salir")
        sel = input("Seleccione (1 o 2): ").strip()
        if sel in ("1", "2"): break
        print("Error: Solo puede ingresar el número 1 o 2.")
      if sel == "2":
        _guardar_y_salir(alumnos, profesores)
        break
    elif op == "7":
      _guardar_y_salir(alumnos, profesores)
      break
    else:
      print("Opción no válida. Seleccione una opción del 1 al 7.")


if __name__ == "__main__":
  menu_principal()
