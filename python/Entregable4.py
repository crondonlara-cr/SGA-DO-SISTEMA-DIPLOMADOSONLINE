from abc import ABC, abstractmethod
from collections import deque
import os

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
PROGRAMAS_PERMITIDOS = ("Diplomado", "Curso", "Bootcamp")
PROGRAMA_POR_DEFECTO = "Curso"
ESPECIALIDADES_PERMITIDAS = (
    "Licenciado",
    "Ingeniero",
    "TSU",
)

DOMINIOS_CORREO_VALIDOS = (
    "gmail.com",
    "hotmail.com",
    "outlook.com",
)

ARCHIVO_ALUMNOS = "alumnos.txt"
ARCHIVO_PROFESORES = "profesores.txt"
ARCHIVO_CERTIFICADOS = "certificados_pendientes.txt"
SEPARADOR_CAMPOS = ","
SEPARADOR_NOTAS = ","


def _normalizar_numero_nota(valor: float) -> int | float:
  return int(valor) if float(valor).is_integer() else float(valor)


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
          "Correo inválido. Use un dominio válido con .com"
          " (gmail.com, hotmail.com, outlook.com, yahoo.com)."
      )
    return correo_correcto


class Alumno(Persona):

  def __init__(
      self,
      cedula: str,
      nombre: str,
      correo: str,
      tipo_programa: str = PROGRAMA_POR_DEFECTO,
      notas=None,
  ):
    super().__init__(cedula, nombre, correo)
    self.tipo_programa = self._validar_tipo_programa(tipo_programa)
    self.notas: list[int | float] = (
        self._validar_notas(notas)
        if notas is not None
        else [NOTA_INICIAL for _ in range(CANTIDAD_NOTAS_BASE)]
    )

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
    return notas_validadas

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


class ProgramaAcademico(ABC):

  def __init__(self, codigo: str, nombre: str, duracion_horas: int):
    self.codigo = codigo
    self.nombre = nombre
    self.duracion_horas = duracion_horas

  @abstractmethod
  def evaluar_aprobacion(self, alumno: Alumno) -> bool:
    """Cada modalidad define su propia regla de aprobación."""
    pass


class Curso(ProgramaAcademico):

  def evaluar_aprobacion(self, alumno: Alumno) -> bool:
    if not alumno.notas:
      return False
    promedio = sum(alumno.notas) / len(alumno.notas)
    return promedio >= NOTA_MINIMA_CURSO


class Diplomado(ProgramaAcademico):

  def evaluar_aprobacion(self, alumno: Alumno) -> bool:
    if not alumno.notas:
      return False
    promedio = sum(alumno.notas) / len(alumno.notas)
    return promedio >= NOTA_MINIMA_DIPLOMADO


class Bootcamp(ProgramaAcademico):

  def evaluar_aprobacion(self, alumno: Alumno) -> bool:
    if not alumno.notas:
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
  with open(ruta_archivo, "w", encoding="utf-8") as archivo:
    for alumno in alumnos:
      notas_texto = SEPARADOR_NOTAS.join(str(n) for n in alumno.notas)
      linea = SEPARADOR_CAMPOS.join([
          alumno.cedula,
          alumno.nombre,
          alumno.correo,
          alumno.tipo_programa,
          notas_texto,
      ])
      archivo.write(linea + "\n")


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
      cedula, nombre, correo, tipo_programa, notas_raw = partes[:5]
      notas = []
      if notas_raw:
        for valor in notas_raw.split(SEPARADOR_NOTAS):
          valor = valor.strip()
          if valor:
            notas.append(float(valor) if "." in valor else int(valor))
      try:
        alumnos.append(Alumno(cedula, nombre, correo, tipo_programa, notas))
      except ValueError:
        continue
  return alumnos


def guardar_profesores(profesores: list, ruta_archivo: str = ARCHIVO_PROFESORES):
  with open(ruta_archivo, "w", encoding="utf-8") as archivo:
    for prof in profesores:
      linea = SEPARADOR_CAMPOS.join([
          prof.cedula,
          prof.nombre,
          prof.correo,
          prof.especialidad,
          prof.materia,
      ])
      archivo.write(linea + "\n")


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


def seleccionar_tipo_programa() -> str:
  opciones = {
      "1": "Diplomado",
      "2": "Curso",
      "3": "Bootcamp",
  }
  while True:
    print("Seleccione el tipo de programa:")
    print("  1. Diplomado")
    print("  2. Curso")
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
      "1": "Licenciado",
      "2": "Ingeniero",
      "3": "TSU",
  }
  while True:
    print("Seleccione la especialidad:")
    print("  1. Licenciado")
    print("  2. Ingeniero")
    print("  3. TSU")
    eleccion = input("Opción (1 a 3): ").strip()
    if eleccion in opciones:
      return opciones[eleccion]
    print(
        "Error: Solo debe ingresar un número del 1 al 3 (sin letras, signos ni"
        " otros números)."
    )


def pedir_una_nota() -> int | float:
  while True:
    try:
      val = float(input(f"Ingrese nota ({NOTA_MINIMA}-{NOTA_MAXIMA}): "))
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
  while True:
    try:
      cedula = input("Cédula: ").strip()
      validar_cedula_unica(cedula, alumnos, profesores)

      nombre = input("Nombre: ").strip()
      correo = input("Correo: ").strip()
      tipo = seleccionar_tipo_programa()

      nuevo_alumno = Alumno(cedula, nombre, correo, tipo)
      alumnos.append(nuevo_alumno)
      print("Alumno registrado en memoria.")
      break
    except ValueError as err:
      print(err)
      reintentar = (
          input("¿Desea intentar registrar el alumno nuevamente? (s/n): ")
          .strip()
          .lower()
      )
      if reintentar != "s":
        break


def registrar_profesor(alumnos: list, profesores: list):
  while True:
    try:
      cedula = input("Cédula: ").strip()
      validar_cedula_unica(cedula, alumnos, profesores)

      nombre = input("Nombre: ").strip()
      correo = input("Correo: ").strip()
      especialidad = seleccionar_especialidad()
      materia = input("Materia: ").strip()

      nuevo_profesor = Profesor(cedula, nombre, correo, especialidad, materia)
      profesores.append(nuevo_profesor)
      print("Profesor registrado en memoria.")
      break
    except ValueError as err:
      print(err)
      reintentar = (
          input("¿Desea intentar registrar el profesor nuevamente? (s/n): ")
          .strip()
          .lower()
      )
      if reintentar != "s":
        break


def registrar_notas_alumno(alumnos: list, pila_notas: PilaHistorial):
  if not alumnos:
    print("\nNo hay alumnos registrados.")
    return

  print("\n--- Alumnos disponibles ---")
  for i, a in enumerate(alumnos, start=1):
    print(f"{i}. {a.nombre} (C.I: {a.cedula}) | Notas actuales: {a.notas}")

  try:
    idx = int(input("Seleccione el número del alumno: ")) - 1
    if idx < 0 or idx >= len(alumnos):
      raise IndexError
  except (ValueError, IndexError):
    print("Selección de alumno inválida.")
    return

  alumno = alumnos[idx]
  if not alumno.notas:
    alumno.notas = [NOTA_INICIAL for _ in range(CANTIDAD_NOTAS_BASE)]

  pos = 0
  for i, nota_actual in enumerate(alumno.notas):
    if nota_actual == NOTA_INICIAL:
      pos = i
      break

  nota_anterior = alumno.notas[pos]
  nueva_nota = pedir_una_nota()
  alumno.actualizar_nota(pos, nueva_nota)

  pila_notas.apilar({
      "Alumno": alumno,
      "indice": pos,
      "nota_anterior": nota_anterior,
      "nota_nueva": alumno.notas[pos],
  })
  print(
      f"Nota registrada para {alumno.nombre}: {alumno.notas[pos]}"
      f" | Notas: {alumno.notas}"
  )


def deshacer_ultimo_registro_nota(
    pila_notas: PilaHistorial, alumnos: list | None = None
):
  ultimo = pila_notas.desapilar()
  if not ultimo:
    print(
        "\nNo hay registros individuales de notas para deshacer en esta sesión"
        " (use la opción 3 primero para registrar o modificar una nota)."
    )
    return

  alumno = ultimo["Alumno"]
  indice = ultimo["indice"]
  nota_anterior = ultimo["nota_anterior"]

  if 0 <= indice < len(alumno.notas):
    alumno.actualizar_nota(indice, nota_anterior)

  if alumnos is not None:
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
    ruta_archivo_alumnos: str = ARCHIVO_ALUMNOS,
    ruta_archivo_certificados: str = ARCHIVO_CERTIFICADOS,
):
  print("\n*************************************************")
  print("--- Generar cola de Certificados ---")
  print("1. Analizar alumnos aprobados y exportar certificados ")
  print("2. Atender siguiente certificado en cola")
  print("3. Ver cola actual de certificados")
  sub = input("Seleccione (1-3): ").strip()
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

    with open(ruta_archivo_certificados, "w", encoding="utf-8") as archivo:
      archivo.write(texto_reporte + "\n")

    print(
        f"\nReporte guardado en '{ruta_archivo_certificados}' en orden FIFO."
    )

  elif sub == "2":
    atendido = cola_certificados.desencolar()
    if atendido is not None:
      print(
          f"\nCertificado Atendido -> [{atendido['cedula']}]"
          f" {atendido['nombre']} | Programa: {atendido['programa']} |"
          f" Promedio Final: {atendido['promedio']}"
      )
    else:
      print("\nLa cola de certificados está vacía.")

  elif sub == "3":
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
  print("\n============================================================")
  print("ALUMNOS REGISTRADOS")
  print("============================================================")
  if not alumnos:
    print("No hay alumnos registrados.")
    print("============================================================")
  else:
    for idx, a in enumerate(alumnos, start=1):
      promedio = a.calcular_promedio()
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
  alumnos = cargar_alumnos()
  profesores = cargar_profesores()
  pila_notas = PilaHistorial()
  cola_certificados = ColaSolicitudes()

  while True:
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
      registrar_notas_alumno(alumnos, pila_notas)

    elif opcion == "4":
      deshacer_ultimo_registro_nota(pila_notas, alumnos)

    elif opcion == "5":
      generar_cola_certificados(cola_certificados)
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
      print("Datos guardados. correctamente.")
      break

    else:
      print("Opción no válida. Seleccione una opción del 1 al 7.")


if __name__ == "__main__":
  menu_principal()
