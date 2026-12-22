import java.io.*;
import java.util.*;

final class Config {
    static final int CEDULA_MINIMA = 1;
    static final int CEDULA_MAXIMA = 40_000_000;
    static final String PREFIJO_CEDULA = "V-";
    static final int CANTIDAD_NOTAS_BASE = 3;
    static final double NOTA_MINIMA = 0.0;
    static final double NOTA_MAXIMA = 20.0;
    static final double NOTA_MINIMA_CURSO = 10.0;
    static final double NOTA_MINIMA_DIPLOMADO = 14.0;
    static final double NOTA_MINIMA_BOOTCAMP = 14.0;
    static final String ARCHIVO_ALUMNOS = "alumnos.txt";
    static final String ARCHIVO_PROFESORES = "profesores.txt";
    static final String ARCHIVO_CERTIFICADOS = "certificados.txt";
    static final String SEP = ";";
    static final String[] DOMINIOS_CORREO_VALIDOS = {
        "gmail.com", "hotmail.com", "outlook.com"
    };

    private Config() {}
}

class Persona {
    private final int cedula;
    private final String nombre;
    private final String correo;

    Persona(int cedula, String nombre, String correo) {
        if (cedula < Config.CEDULA_MINIMA || cedula > Config.CEDULA_MAXIMA) {
            throw new IllegalArgumentException(
                "Cédula fuera de rango (" + Config.CEDULA_MINIMA + "-" + Config.CEDULA_MAXIMA + ")."
            );
        }
        this.nombre = validarNombre(nombre);
        this.correo = validarCorreo(correo);
        this.cedula = cedula;
    }

    public int getCedula() { return cedula; }
    public String getNombre() { return nombre; }
    public String getCorreo() { return correo; }
    public String getCedulaFormateada() { return Config.PREFIJO_CEDULA + cedula; }

    public static String validarNombre(String nombre) {
        if (nombre == null) {
            throw new IllegalArgumentException("El nombre no puede estar vacío.");
        }
        String limpio = nombre.trim().replaceAll("\\s+", " ");
        if (limpio.length() < 2) {
            throw new IllegalArgumentException("El nombre debe tener al menos 2 letras.");
        }
        for (int i = 0; i < limpio.length(); i++) {
            char c = limpio.charAt(i);
            if (!Character.isLetter(c) && !Character.isSpaceChar(c)) {
                throw new IllegalArgumentException("El nombre solo puede tener letras y espacios.");
            }
        }
        return limpio;
    }

    public static String validarCorreo(String correo) {
        if (correo == null || correo.isBlank() || correo.contains(" ")) {
            throw new IllegalArgumentException("Correo inválido.");
        }
        String norm = correo.trim().toLowerCase();
        int arroba = norm.indexOf('@');
        if (arroba <= 0 || arroba != norm.lastIndexOf('@')) {
            throw new IllegalArgumentException("El correo debe tener un solo '@'.");
        }
        String dominio = norm.substring(arroba + 1);
        for (String permitido : Config.DOMINIOS_CORREO_VALIDOS) {
            if (dominio.equals(permitido)) {
                return norm;
            }
        }
        throw new IllegalArgumentException("Dominio no permitido: " + dominio);
    }
}

class Alumno extends Persona {
    private final String modalidad;
    private final List<Double> notasCargadas = new ArrayList<>();

    Alumno(int cedula, String nombre, String correo, String modalidad) {
        super(cedula, nombre, correo);
        if (!"Curso".equals(modalidad) && !"Diplomado".equals(modalidad) && !"Bootcamp".equals(modalidad)) {
            throw new IllegalArgumentException("Modalidad inválida: " + modalidad);
        }
        this.modalidad = modalidad;
    }

    public String getModalidad() { return modalidad; }
    public List<Double> getNotasCargadas() { return List.copyOf(notasCargadas); }
    public boolean estaCompletoDeNotas() { return notasCargadas.size() >= Config.CANTIDAD_NOTAS_BASE; }

    public void agregarNota(double nota) {
        if (nota < Config.NOTA_MINIMA || nota > Config.NOTA_MAXIMA) {
            throw new IllegalArgumentException("La nota debe estar entre 0 y 20.");
        }
        if (estaCompletoDeNotas()) {
            throw new IllegalStateException("Ya tiene las 3 notas registradas.");
        }
        notasCargadas.add(nota);
    }

    public boolean quitarUltimaNota() {
        if (notasCargadas.isEmpty()) return false;
        notasCargadas.remove(notasCargadas.size() - 1);
        return true;
    }

    public double calcularPromedio() {
        if (notasCargadas.isEmpty()) return 0.0;
        double suma = 0.0;
        for (double n : notasCargadas) suma += n;
        return suma / notasCargadas.size();
    }

    public boolean isAprobado() {
        if (!estaCompletoDeNotas()) return false;
        double promedio = calcularPromedio();
        switch (modalidad) {
            case "Curso": return promedio >= Config.NOTA_MINIMA_CURSO;
            case "Diplomado": return promedio >= Config.NOTA_MINIMA_DIPLOMADO;
            case "Bootcamp":
                for (double n : notasCargadas) {
                    if (n < Config.NOTA_MINIMA_BOOTCAMP) return false;
                }
                return true;
            default: return false;
        }
    }

    public String getEstadoEvaluacion() {
        if (!estaCompletoDeNotas()) {
            return "INCOMPLETO (" + notasCargadas.size() + "/" + Config.CANTIDAD_NOTAS_BASE + ")";
        }
        return isAprobado() ? "APROBADO" : "REPROBADO";
    }

    public String serializar() {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < notasCargadas.size(); i++) {
            if (i > 0) sb.append(",");
            sb.append(notasCargadas.get(i));
        }
        return getCedula() + Config.SEP + getNombre() + Config.SEP + getCorreo()
            + Config.SEP + modalidad + Config.SEP + sb;
    }

    public String mostrarResumen() {
        return "Alumno: " + getNombre()
            + " | Cédula: " + getCedulaFormateada()
            + " | Correo: " + getCorreo()
            + " | Modalidad: " + modalidad
            + " | Notas: " + notasCargadas
            + " | Promedio: " + String.format("%.2f", calcularPromedio())
            + " | Estado: " + getEstadoEvaluacion();
    }
}

class Profesor extends Persona {
    private final String especialidad;
    private final String materia;

    Profesor(int cedula, String nombre, String correo, String especialidad, String materia) {
        super(cedula, nombre, correo);
        this.especialidad = validarEspecialidad(especialidad);
        this.materia = validarMateria(materia);
    }

    public String getEspecialidad() { return especialidad; }
    public String getMateria() { return materia; }

    private static String validarEspecialidad(String esp) {
        if (esp == null) throw new IllegalArgumentException("Especialidad inválida.");
        String limpio = esp.trim();
        if ("Ingeniero".equalsIgnoreCase(limpio)) return "Ingeniero";
        if ("Licenciado".equalsIgnoreCase(limpio)) return "Licenciado";
        if ("TSU".equalsIgnoreCase(limpio)) return "TSU";
        throw new IllegalArgumentException("Especialidad inválida: " + esp);
    }

    public static String validarMateria(String materia) {
        if (materia == null || materia.isBlank()) {
            throw new IllegalArgumentException("La materia no puede estar vacía.");
        }
        return materia.trim().replaceAll("\\s+", " ");
    }

    public String serializar() {
        return getCedula() + Config.SEP + getNombre() + Config.SEP + getCorreo()
            + Config.SEP + especialidad + Config.SEP + materia;
    }

    public String mostrarResumen() {
        return "Profesor: " + getNombre()
            + " | Cédula: " + getCedulaFormateada()
            + " | Correo: " + getCorreo()
            + " | Especialidad: " + especialidad
            + " | Materia: " + materia;
    }
}

class MovimientoNota {
    private final Alumno alumno;
    private final double nota;
    private final int numeroNota;

    MovimientoNota(Alumno alumno, double nota, int numeroNota) {
        this.alumno = alumno;
        this.nota = nota;
        this.numeroNota = numeroNota;
    }

    public Alumno getAlumno() { return alumno; }

    public String mostrarResumen() {
        return "Nota #" + numeroNota + " (" + nota + ") de "
            + alumno.getNombre() + " (" + alumno.getCedulaFormateada() + ")";
    }
}

public class Entragable5_1 {
    private static long ultimoMtimeAlumnos = -1L;
    private static long ultimoMtimeProfesores = -1L;

    private static int parsearCedula(String entrada) {
        String limpia = entrada.trim();
        if (limpia.toUpperCase().startsWith(Config.PREFIJO_CEDULA)) {
            limpia = limpia.substring(Config.PREFIJO_CEDULA.length()).trim();
        }
        return Integer.parseInt(limpia);
    }

    private static boolean cedulaExiste(int cedula, List<Alumno> alumnos, List<Profesor> profesores) {
        for (Alumno a : alumnos) if (a.getCedula() == cedula) return true;
        for (Profesor p : profesores) if (p.getCedula() == cedula) return true;
        return false;
    }

    private static void guardarAlumnos(List<Alumno> alumnos) {
        try (PrintWriter out = new PrintWriter(new BufferedWriter(new FileWriter(Config.ARCHIVO_ALUMNOS)))) {
            for (Alumno a : alumnos) out.println(a.serializar());
            ultimoMtimeAlumnos = new File(Config.ARCHIVO_ALUMNOS).lastModified();
        } catch (IOException e) {
            System.out.println("Error al guardar alumnos: " + e.getMessage());
        }
    }

    private static void cargarAlumnos(List<Alumno> alumnos) {
        File archivo = new File(Config.ARCHIVO_ALUMNOS);
        if (!archivo.exists()) return;
        List<Alumno> cargados = new ArrayList<>();
        try (BufferedReader br = new BufferedReader(new FileReader(archivo))) {
            String linea;
            while ((linea = br.readLine()) != null) {
                String trimmed = linea.trim();
                if (trimmed.isEmpty()) continue;
                String[] partes = trimmed.split(Config.SEP, -1);
                if (partes.length < 4) continue;
                try {
                    int cedula = Integer.parseInt(partes[0].trim());
                    Alumno a = new Alumno(cedula, partes[1], partes[2], partes[3]);
                    if (partes.length >= 5 && !partes[4].isBlank()) {
                        for (String rawNota : partes[4].split(",")) {
                            String nStr = rawNota.trim();
                            if (!nStr.isEmpty()) a.agregarNota(Double.parseDouble(nStr));
                        }
                    }
                    cargados.add(a);
                } catch (RuntimeException ignored) {}
            }
            alumnos.clear();
            alumnos.addAll(cargados);
            ultimoMtimeAlumnos = archivo.lastModified();
        } catch (IOException e) {
            System.out.println("Error al leer alumnos: " + e.getMessage());
        }
    }

    private static void guardarProfesores(List<Profesor> profesores) {
        try (PrintWriter out = new PrintWriter(new BufferedWriter(new FileWriter(Config.ARCHIVO_PROFESORES)))) {
            for (Profesor p : profesores) out.println(p.serializar());
            ultimoMtimeProfesores = new File(Config.ARCHIVO_PROFESORES).lastModified();
        } catch (IOException e) {
            System.out.println("Error al guardar profesores: " + e.getMessage());
        }
    }

    private static void cargarProfesores(List<Profesor> profesores) {
        File archivo = new File(Config.ARCHIVO_PROFESORES);
        if (!archivo.exists()) return;
        List<Profesor> cargados = new ArrayList<>();
        try (BufferedReader br = new BufferedReader(new FileReader(archivo))) {
            String linea;
            while ((linea = br.readLine()) != null) {
                String trimmed = linea.trim();
                if (trimmed.isEmpty()) continue;
                String[] partes = trimmed.split(Config.SEP, -1);
                if (partes.length < 5) continue;
                try {
                    int cedula = Integer.parseInt(partes[0].trim());
                    cargados.add(new Profesor(cedula, partes[1], partes[2], partes[3], partes[4]));
                } catch (RuntimeException ignored) {}
            }
            profesores.clear();
            profesores.addAll(cargados);
            ultimoMtimeProfesores = archivo.lastModified();
        } catch (IOException e) {
            System.out.println("Error al leer profesores: " + e.getMessage());
        }
    }

    private static void sincronizarArchivos(List<Alumno> alumnos, List<Profesor> profesores, boolean forzar) {
        File fAlumnos = new File(Config.ARCHIVO_ALUMNOS);
        if (fAlumnos.exists() && (forzar || fAlumnos.lastModified() != ultimoMtimeAlumnos)) {
            cargarAlumnos(alumnos);
        }
        File fProfesores = new File(Config.ARCHIVO_PROFESORES);
        if (fProfesores.exists() && (forzar || fProfesores.lastModified() != ultimoMtimeProfesores)) {
            cargarProfesores(profesores);
        }
    }

    private static void guardarCertificados(Queue<String> colaCertificados) {
        try (PrintWriter out = new PrintWriter(new BufferedWriter(new FileWriter(Config.ARCHIVO_CERTIFICADOS)))) {
            for (String cert : colaCertificados) out.println(cert);
        } catch (IOException e) {
            System.out.println("Error al guardar certificados: " + e.getMessage());
        }
    }

    private static int pedirCedulaUnica(Scanner scanner, List<Alumno> alumnos, List<Profesor> profesores) {
        while (true) {
            System.out.print("Cédula (ej. 12345678 o V-12345678): ");
            try {
                int cedula = parsearCedula(scanner.nextLine());
                if (cedula < Config.CEDULA_MINIMA || cedula > Config.CEDULA_MAXIMA) {
                    System.out.println("Cédula fuera de rango.");
                    continue;
                }
                if (cedulaExiste(cedula, alumnos, profesores)) {
                    System.out.println("Esa cédula ya está registrada.");
                    continue;
                }
                return cedula;
            } catch (NumberFormatException e) {
                System.out.println("Ingrese solo números en la cédula.");
            }
        }
    }

    private static String pedirNombre(Scanner scanner) {
        while (true) {
            System.out.print("Nombre: ");
            try { return Persona.validarNombre(scanner.nextLine()); }
            catch (IllegalArgumentException e) { System.out.println(e.getMessage()); }
        }
    }

    private static String pedirCorreo(Scanner scanner) {
        while (true) {
            System.out.print("Correo: ");
            try { return Persona.validarCorreo(scanner.nextLine()); }
            catch (IllegalArgumentException e) { System.out.println(e.getMessage()); }
        }
    }

    private static void registrarAlumno(Scanner scanner, List<Alumno> alumnos, List<Profesor> profesores) {
        sincronizarArchivos(alumnos, profesores, false);
        int cedula = pedirCedulaUnica(scanner, alumnos, profesores);
        String nombre = pedirNombre(scanner);
        String correo = pedirCorreo(scanner);

        String modalidad;
        while (true) {
            System.out.println("Programa: 1. Curso | 2. Diplomado | 3. Bootcamp");
            System.out.print("Opción (1-3): ");
            switch (scanner.nextLine().trim()) {
                case "1": modalidad = "Curso"; break;
                case "2": modalidad = "Diplomado"; break;
                case "3": modalidad = "Bootcamp"; break;
                default: System.out.println("Elija 1, 2 o 3."); continue;
            }
            break;
        }

        alumnos.add(new Alumno(cedula, nombre, correo, modalidad));
        guardarAlumnos(alumnos);
        System.out.println("Alumno guardado en " + Config.ARCHIVO_ALUMNOS + ".");
    }

    private static void registrarProfesor(Scanner scanner, List<Alumno> alumnos, List<Profesor> profesores) {
        sincronizarArchivos(alumnos, profesores, false);
        int cedula = pedirCedulaUnica(scanner, alumnos, profesores);
        String nombre = pedirNombre(scanner);
        String correo = pedirCorreo(scanner);

        String especialidad;
        while (true) {
            System.out.println("Especialidad: 1. Ingeniero | 2. Licenciado | 3. TSU");
            System.out.print("Opción (1-3): ");
            switch (scanner.nextLine().trim()) {
                case "1": especialidad = "Ingeniero"; break;
                case "2": especialidad = "Licenciado"; break;
                case "3": especialidad = "TSU"; break;
                default: System.out.println("Elija 1, 2 o 3."); continue;
            }
            break;
        }

        String materia;
        while (true) {
            System.out.print("Materia: ");
            try { materia = Profesor.validarMateria(scanner.nextLine()); break; }
            catch (IllegalArgumentException e) { System.out.println(e.getMessage()); }
        }

        profesores.add(new Profesor(cedula, nombre, correo, especialidad, materia));
        guardarProfesores(profesores);
        System.out.println("Profesor guardado en " + Config.ARCHIVO_PROFESORES + ".");
    }

    private static void registrarNotasAlumno(Scanner scanner, List<Alumno> alumnos, List<Profesor> profesores, Deque<MovimientoNota> historial) {
        sincronizarArchivos(alumnos, profesores, false);
        if (alumnos.isEmpty()) {
            System.out.println("No hay alumnos registrados (0).");
            return;
        }

        System.out.println("Alumnos registrados: " + alumnos.size());
        Alumno encontrado = null;
        while (encontrado == null) {
            System.out.print("Cédula del alumno: ");
            try {
                int cedula = parsearCedula(scanner.nextLine());
                for (Alumno a : alumnos) {
                    if (a.getCedula() == cedula) { encontrado = a; break; }
                }
                if (encontrado == null) System.out.println("Alumno no encontrado.");
            } catch (NumberFormatException e) {
                System.out.println("Ingrese una cédula válida.");
            }
        }

        if (encontrado.estaCompletoDeNotas()) {
            System.out.println("Ya tiene las 3 notas completas: " + encontrado.getNotasCargadas());
            return;
        }

        int numNota = encontrado.getNotasCargadas().size() + 1;
        double nota;
        while (true) {
            System.out.print("Nota #" + numNota + " (0-20): ");
            try {
                nota = Double.parseDouble(scanner.nextLine().trim().replace(',', '.'));
                if (nota < Config.NOTA_MINIMA || nota > Config.NOTA_MAXIMA) {
                    System.out.println("La nota debe estar entre 0 y 20.");
                    continue;
                }
                break;
            } catch (NumberFormatException e) {
                System.out.println("Ingrese un número válido.");
            }
        }

        encontrado.agregarNota(nota);
        historial.push(new MovimientoNota(encontrado, nota, numNota));
        guardarAlumnos(alumnos);
        System.out.println("Nota #" + numNota + " guardada. Notas: " + encontrado.getNotasCargadas());
    }

    private static void deshacerUltimaNota(List<Alumno> alumnos, List<Profesor> profesores, Deque<MovimientoNota> historial) {
        sincronizarArchivos(alumnos, profesores, false);
        if (historial.isEmpty()) {
            System.out.println("No hay notas para deshacer.");
            return;
        }
        MovimientoNota ultimo = historial.pop();
        ultimo.getAlumno().quitarUltimaNota();
        guardarAlumnos(alumnos);
        System.out.println("Se deshizo: " + ultimo.mostrarResumen());
    }

    private static void gestionarCertificados(Scanner scanner, List<Alumno> alumnos, List<Profesor> profesores, Queue<String> colaCertificados) {
        sincronizarArchivos(alumnos, profesores, false);
        System.out.println("1. Analizar aprobados y exportar certificados");
        System.out.println("2. Ver cola actual de certificados");
        System.out.print("Seleccione (1-2): ");
        String sub = scanner.nextLine().trim();

        switch (sub) {
            case "1":
                colaCertificados.clear();
                for (Alumno a : alumnos) {
                    if (a.isAprobado()) {
                        colaCertificados.offer(
                            a.getCedulaFormateada() + " | " + a.getNombre() + " | " + a.getModalidad()
                                + " | Promedio: " + String.format("%.2f", a.calcularPromedio())
                        );
                    }
                }
                guardarCertificados(colaCertificados);
                System.out.println("Certificados exportados (" + colaCertificados.size() + ") en " + Config.ARCHIVO_CERTIFICADOS + ".");
                for (String cert : colaCertificados) System.out.println("  - " + cert);
                break;
            case "2":
                System.out.println("Cola de certificados (" + colaCertificados.size() + "):");
                for (String cert : colaCertificados) System.out.println("  - " + cert);
                break;
            default:
                System.out.println("Opción inválida.");
                break;
        }
    }

    private static void mostrarReporteGeneral(List<Alumno> alumnos, List<Profesor> profesores, Queue<String> colaCertificados) {
        sincronizarArchivos(alumnos, profesores, false);
        System.out.println("Alumnos (" + alumnos.size() + "):");
        for (Alumno a : alumnos) System.out.println("  - " + a.mostrarResumen());
        System.out.println("Profesores (" + profesores.size() + "):");
        for (Profesor p : profesores) System.out.println("  - " + p.mostrarResumen());
        System.out.println("Certificados en cola (" + colaCertificados.size() + "):");
        for (String cert : colaCertificados) System.out.println("  - " + cert);
    }

    public static void main(String[] args) {
        List<Alumno> alumnos = new ArrayList<>();
        List<Profesor> profesores = new ArrayList<>();
        Deque<MovimientoNota> historialNotas = new ArrayDeque<>();
        Queue<String> colaCertificados = new LinkedList<>();

        sincronizarArchivos(alumnos, profesores, true);

        try (Scanner scanner = new Scanner(System.in)) {
            String opcion;
            do {
                sincronizarArchivos(alumnos, profesores, false);
                System.out.println("\n============================================");
                System.out.println("SGA-DO: SISTEMA DIPLOMADOSONLINE");
                System.out.println("1. Registrar Alumno");
                System.out.println("2. Registrar Profesor");
                System.out.println("3. Registrar Notas a un Alumno");
                System.out.println("4. Deshacer Último Registro de Nota");
                System.out.println("5. Generar Cola de Certificados");
                System.out.println("6. Mostrar Reporte General");
                System.out.println("7. Salir");
                System.out.println("============================================");
                System.out.print("Seleccione (1-7): ");
                opcion = scanner.nextLine().trim();

                switch (opcion) {
                    case "1": registrarAlumno(scanner, alumnos, profesores); break;
                    case "2": registrarProfesor(scanner, alumnos, profesores); break;
                    case "3": registrarNotasAlumno(scanner, alumnos, profesores, historialNotas); break;
                    case "4": deshacerUltimaNota(alumnos, profesores, historialNotas); break;
                    case "5": gestionarCertificados(scanner, alumnos, profesores, colaCertificados); break;
                    case "6": mostrarReporteGeneral(alumnos, profesores, colaCertificados); break;
                    case "7":
                        guardarAlumnos(alumnos);
                        guardarProfesores(profesores);
                        System.out.println("Datos guardados. Saliendo...");
                        break;
                    default: System.out.println("Opción no válida."); break;
                }
            } while (!"7".equals(opcion));
        }
    }
}