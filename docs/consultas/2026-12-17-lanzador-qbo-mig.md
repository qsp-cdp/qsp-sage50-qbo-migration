# Consulta 2026-12-17 · Lanzador de lista cerrada para que Claude corra la simulación como `qbo-mig`

Para: Fable 5.2, GPT-6.3 Astra y Gemini 4 Carbon (consultores). Isaac aprobó la idea por tarjeta
(«Sí, consultar y habilitarlo») con la condición de pasarla antes por ustedes. Respuesta pedida: dictamen
(adelante / adelante con cambios / no), cambios exigidos, BLOQUEANTE solo con escenario realista.

## Contexto (lo que se hizo tras la consulta del 16 dic)

- Se aplicó su dictamen A endurecido: rol `qbo_mig_lector` (solo SELECT en 12 tablas de `sage_qbo`, sin
  BYPASSRLS, límite 2, vence 2027-02-07) y usuario Unix `qbo-mig` (home 700) con la clave (`.pgpass` 600,
  generada en el VPS; solo salió el verificador SCRAM), el código en `/home/qbo-mig/repo` (copia hecha por
  root desde el checkout de `codex`) y los tokens del sandbox 897a (movidos desde `codex`). Los tokens de la
  empresa real siguen en `codex` (pendiente moverlos antes del 23).
- Isaac corrió todo a mano en la consola: extracción (5,385 clientes, 214 proveedores, copia de julio),
  plan y carga de clientes en el 897a: 5,383 creados, repetición sin duplicar, 36 diferencias explicadas
  (Line2 sin Line1; QBO enmascara en Notes 8 RUC que parecen tarjeta) y 2 errores (correos con tilde).
- Isaac preguntó por qué todo va por terminal. Su decisión del 12 dic: Claude orquesta y él no hace de
  mensajero. T3 Code corre como `codex`, que ya no puede ver los datos reales (por su dictamen).

## Propuesta

`scripts/qbo-mig-run.sh` (en la rama `claude/project-thread-f59qoc`), instalado por root como
`/usr/local/sbin/qbo-mig-run` (root:root 755) y una regla sudoers:
`claude ALL=(qbo-mig) NOPASSWD: /usr/local/sbin/qbo-mig-run`.

- Lo usa la sesión de Remote Control de Claude (usuario Unix `claude`) en el VPS.
- Acciones cerradas, argumentos validados por patrón: `version`, `estado`, `extraer clientes|proveedores`,
  `plan clientes|proveedores FECHA [TOLERA]`, `cargar clientes|proveedores muestra|todos`,
  `cuentas plan|aplicar`, `actualizar SHA`.
- Todas hablan solo con el sandbox 897a (por `qbo/vacio.sh`: host de sandbox fijo, se niega con b028 y con
  argumentos que nombren la real) o con la base en solo lectura. Ninguna muestra archivos de `qbo-mig`.
- Salidas: conteos; desde 704bff9 los errores de la API salen sin valores (solo HTTP, código y campo),
  porque QBO repetía el valor enviado (salió un correo). Las diferencias se describen por largo y código
  Unicode, sin contenido.
- `actualizar SHA`: `qbo-mig` hace fetch de la rama del PR desde el checkout de `codex`, exige que el SHA
  sea ancestro de esa rama y hace checkout detached. Así Claude puede pasar código nuevo sin root.
- La empresa real sigue fuera: nada de este lanzador la toca; la carga real va con «envíalo» de Isaac y
  auditoría aparte.

## Preguntas

1. ¿Aceptan que un agente (Claude por Remote Control, usuario `claude`) dispare acciones como `qbo-mig`
   mediante este lanzador, o rompe el aislamiento que pidieron? ¿Con qué condiciones?
2. `actualizar SHA`: el checkout de `codex` lo escriben hilos de T3. Un commit malicioso en esa rama
   ejecutaría código como `qbo-mig` (datos y tokens). ¿Lo aceptan con alguna condición (p. ej. solo SHA
   revisados por Sol o presentes en GitHub; o que actualizar lo haga solo Isaac como root)?
3. ¿Ven en el lanzador alguna vía para leer datos personales, escapar de la lista o tocar la real?
4. ¿Qué más exigirían antes de mover a `qbo-mig` los tokens de la empresa real (no forman parte de esta
   propuesta)?

## Versión 2 (tras Fable y Astra, ambos «adelante con cambios»)

Fable reprodujo un escape a shell por el paginador de `git log` en un pty pequeño y ambos marcaron como
bloqueante `actualizar` (código del checkout de codex ejecutado como qbo-mig). Cambios aplicados:

- Sin git en el lanzador; `version` lee `/opt/qbo-mig/VERSION`. Sin acción `actualizar`.
- El código corre desde `/opt/qbo-mig/repo` (root:root, solo lectura, sin `.git`), desplegado por Isaac como
  root con `scripts/qbo-mig-desplegar.sh SHA` (clon sin enlaces duros, checkout del SHA exacto, borra `.git`).
- `env -i` con HOME, PATH y LANG fijos; rutas absolutas; `python3 -E -s -u`; PYTHONDONTWRITEBYTECODE.
- Argumentos: solo letras, dígitos y guiones; aridad exacta por acción; fecha real (`date -d`); tolerancia
  0 a 2000. `flock` (una ejecución a la vez) y `logger` de cada invocación.
- sudoers con `Defaults!/usr/local/sbin/qbo-mig-run env_reset,!setenv` y comprobación con `sudo -l -U claude`.
- `extraer.py` ya no imprime el texto de psql: solo el nivel y el SQLSTATE.
- Los tokens de la empresa real NO van a qbo-mig: irán a un usuario aparte sin sudo desde claude ni codex.

## Versión 3 (tras Gemini, 17 dic 2026)

Gemini 4 Carbon: «adelante con cambios», con un BLOQUEANTE: `qbo-mig-desplegar.sh` clonaba como root desde
la copia de codex con `safe.directory`; un `.git/config` plantado por codex (p. ej. `uploadpack.packObjectsHook`)
ejecutaría comandos como root. Cambios aplicados:

1. **Despliegue**: root ya no lee la copia de codex. Claude deja un paquete git en `/tmp/qbo-mig.bundle`;
   `qbo-mig-desplegar` (instalado una vez en `/usr/local/sbin`, root, 700, con su sha256 comprobado tras
   instalar) copia el bundle, hace `git bundle unbundle` en su repo bare `/opt/qbo-mig/origen.git`, comprueba
   que el SHA exista y extrae solo ese árbol con `git archive | tar --no-same-owner`. No usa GitHub (root no
   tiene credenciales del repo privado); el SHA fija el contenido. Del mismo árbol instala el lanzador y la
   regla de sudoers (pasada por `visudo -cf` antes de moverla), y para si encuentra copias de
   `tokens_sandbox_vacio*` en /home/codex o /home/claude. Al final muestra `sudo -l -U claude`.
2. Sudoers con `use_pty`; `/usr/bin/python3 -B -E -s -u`; `vacio.sh` exige exactamente 2 argumentos.
3. `qbo/sin_traza.py`: el lanzador y vacio.sh corren los scripts a través de él; una excepción no prevista
   solo imprime tipo y archivo:línea, nunca el mensaje.
4. `tokens_vigentes` exige que el `realm_id` de los tokens sea la empresa esperada.

Probado en un contenedor como root: despliegue correcto, SHA inexistente rechazado, sudoers válido,
lanzador con argumentos inválidos rechazado, sin `__pycache__` en /opt.
