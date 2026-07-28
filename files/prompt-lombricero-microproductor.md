# Prompt para Claude Code — App Lombricero (microproductor)

> **Cómo usar:** edita solo el bloque **⚙️ PARÁMETROS** y los archivos de
> `contenido/` (precios y lecciones). Pega todo este contenido en Claude Code
> dentro de una carpeta que **ya contenga la carpeta `contenido/`** (con
> `comercial.json` y `educacion.json`) y deja que construya el repo completo.

---

## ⚙️ PARÁMETROS — *(EDITA AQUÍ)*

```yaml
nombre_app: "Lombricero"
para_quien: "Microproductores rurales de El Guayabo (Yaracuy)"
idioma: "Español venezolano sencillo"
audio: true            # leer en voz alta lecciones y textos clave (voz del navegador, gratis)
puerto_frontend: 3000
puerto_backend: 8000

# Los 3 módulos (este es el alcance de esta fase; 'Luego' se agrega más)
modulos:
  - "Inicio / La oportunidad (promoción + calculadora '¿cuánto puedo ganar?')"
  - "Quiero vender / comprar (manifestar intención sobre los 4 productos)"
  - "Aprender (buenas prácticas, visual, con audio opcional)"

# Destino de las intenciones de compra/venta
intenciones:
  enviar_a_backend: true   # si es false, solo se guardan en el teléfono (modo demo)
  contacto_coordinador: "WhatsApp"   # canal de respaldo que se muestra al usuario
```

**Marca (de la pieza WormPool · Lombricero — no inventar colores):**
```
verde   #1F5C3F   (principal, encabezados, botones)
verde2  #3D8361   (acentos, total de ganancia)
tierra  #C8643C   (precios, resaltados, alertas suaves)
crema   #F7F3EC   (fondo de tarjetas/hoja)
tinta   #262420   (texto principal)
suave   #5A574E   (texto secundario)
linea   #E4DCCD   (bordes)
Tipografías: títulos "Bricolage Grotesque" (700/800); texto "Instrument Sans".
```

---

## 🎯 Objetivo y público

App (PWA) para que el **microproductor rural** haga 3 cosas, en lenguaje muy
sencillo y **enfocado en lo visual**:
1. **Ver la oportunidad:** entender cuánto puede ganar y por qué vale la pena entrar.
2. **Avisar que quiere vender o comprar** lombrices, humus, inóculo y lixiviado.
3. **Aprender** las mejores prácticas de lombricultura.

Usuario real: ocupado, **baja alfabetización digital y a veces lectora**, teléfono
Android de gama baja, datos caros e intermitentes, usándola **de pie, al sol, con
las manos sucias**. Regla de oro: si tu vecina mayor que nunca usó una app no puede
hacerlo sola, falla el diseño, no la persona.

---

## 📐 Arquitectura del repo a generar

```
lombricero-app/
├── contenido/                 # YA EXISTE — el contenido editable (no lo sobreescribas)
│   ├── comercial.json         # precios, estimado, bonos, productos
│   └── educacion.json         # lecciones
├── frontend/                  # React 18 + TS + Vite + PWA
│   ├── public/contenido/      # copia/symlink de ../../contenido para servirlo
│   └── src/
│       ├── data/cargarContenido.ts   # lee los JSON al iniciar
│       ├── paginas/Inicio.tsx        # módulo 1
│       ├── paginas/Intencion.tsx     # módulo 2
│       ├── paginas/Aprender.tsx      # módulo 3
│       ├── componentes/  (Icono, BotonGrande, TarjetaPrecio, SelectorCantidad,
│       │                  IndicadorOffline, BotonAudio, NavInferior, Modal)
│       ├── offline/ (idb + cola de sincronización por uuid)
│       └── marca/ (tailwind-preset con los tokens lombri-*)
├── backend/                   # FastAPI mínimo: solo recibe intenciones (si está activo)
│   └── app/ (main, models, schemas, api/intenciones.py, api/sync.py, core)
├── iniciar.bat                # Windows: levanta backend + frontend
├── iniciar.sh
└── README.md
```

**App orientada a contenido:** las pantallas se construyen **leyendo
`contenido/*.json`**, no con textos/precios escritos en el código. Cambiar un
precio o una lección = editar el JSON, recargar, listo. Si te ves escribiendo un
precio o un texto de lección dentro de un `.tsx`, deténte: va en el JSON.

**Íconos:** los JSON traen nombres de ícono (`worm`, `drop`, `seedling`, `money`…).
Mapea cada nombre a un ícono grande y claro (usa un set libre tipo `lucide-react`,
o emojis grandes como respaldo). El significado nunca debe depender solo de leer.

---

## 🧩 Los 3 módulos

### Módulo 1 — Inicio / La oportunidad
Versión interactiva de la pieza "Lo que puedes ganar con tus lombrices", leyendo
`comercial.json`:
- Encabezado verde con el título y "Tú cuidas la cama. Nosotros te compramos todo."
- **3 tarjetas de precio** (de `precios_compra_proyecto.items`): ícono grande,
  qué es, subtítulo y precio en color tierra con su unidad.
- **Bloque del total** (de `estimacion_mensual`): el monto grande ($116) + desglose
  en chips + la nota de que crece con el tiempo.
- **Calculadora "¿cuánto puedo ganar?"**: un `SelectorCantidad` grande (botones
  − / + ) para el **número de camas** (1 a 10). Resultado = `nº camas ×
  estimacion_mensual.total_usd`, mostrado en grande con el desglose proporcional.
  Sin teclado: solo tocar.
- **Garantía** (recuadro) y **"Cómo ganar más"** (3 pasos de `bonos.items`).
- Pie: "No estás solo. Un técnico te visita y te ayuda."
- Un botón grande lleva al módulo 2: **"Quiero participar / vender"**.

### Módulo 2 — Quiero vender / comprar
Captura de **intención** (no es una tienda; el coordinador organiza el acopio o la
entrega de inóculo después). Flujo corto, un paso por pantalla, sin escribir salvo
lo imprescindible:
1. **¿Qué quieres hacer?** dos botones grandes: **Vender** (lo que produzco) /
   **Comprar** (lo que necesito).
2. **¿Qué producto?** tarjetas tocables de `productos_intencion.items` filtradas por
   la dirección elegida (`dir`). Ícono + nombre grandes.
3. **¿Cuánto?** `SelectorCantidad` con la unidad del producto (kg / litros), por
   tocar; opción "no estoy seguro / lo que salga".
4. **Confirmar:** resumen visual ("Quieres **vender 20 kg de humus**") + botón
   grande **Avisar**. Al confirmar: se guarda **offline** con un `uuid` y muestra
   **✔ guardado** (o **⏳ pendiente** si no hay señal); se encola para sincronizar.
5. Mostrar el **contacto del coordinador** (de `intenciones.contacto_coordinador`)
   como respaldo: "Si quieres, también puedes avisar por WhatsApp."
- Pantalla **"Mis avisos"**: lista simple de intenciones enviadas con su estado
  (✔ enviado / ⏳ pendiente).

### Módulo 3 — Aprender
Lee `educacion.json`. Lista de **lecciones como tarjetas grandes** (ícono + título).
Al abrir una lección:
- **Objetivo** ("Qué vas a lograr"), pasos numerados grandes (con marca SÍ/NO en
  verde/tierra cuando el paso trae `tipo`), recuadro **⚠️ Cuidado** y **✅ Señal de
  que va bien** cuando existan.
- Si `audio: true`, un **botón de bocina** que lee en voz alta el objetivo y los
  pasos con la voz del navegador (`speechSynthesis`, español); funciona sin datos.
- Navegación "Siguiente lección" para recorrerlas como un curso corto.

---

## 🔒 Reglas que NO cambian

### Diseño inclusivo (obligatorio)
- **Reconocer, no recordar:** todo por tocar; nada de escribir lo que se puede elegir.
- **Selección y +/−**, no campos numéricos abstractos. Fecha por defecto = hoy.
- **Botones grandes** (≥ 48 px, bien separados) con **ícono + palabra común**
  ("Guardar", "Avisar"; nunca "Enviar registro").
- **No depender solo de leer:** ícono + color + texto corto juntos.
- **Lenguaje:** verbos de acción, frases cortas, español venezolano. Sin jerga de
  sistema ("sincronizar", "offline", "perfil"); usa "✔ guardado / ⏳ pendiente".
- **Mostrar el porqué pronto:** la ganancia visible desde la primera pantalla.

### Offline-first
- Promo y educación **100% locales** (sin red). La intención se guarda en
  **IndexedDB** primero y se encola; la UI **nunca** se bloquea esperando la red.
- Cola de sync **idempotente por `uuid`** (no duplica al reconectar). Indicador
  visible simple.

### Trampas del entorno *(ya resueltas — no repetir)*
- Proxy de Vite a **`http://127.0.0.1:8000`**, NUNCA `localhost` (Windows → IPv6).
- En el fondo claro `crema`/`lombri-fondo`: **NO** usar `text-white` (se vuelve invisible).
- Si hay PIN/auth en el futuro: login devuelve **campos planos**; `bcrypt==3.2.2`
  con `passlib==1.7.4`; `print` ASCII en scripts de Windows.

### Stack fijo
React 18 + TS + Vite + PWA (`vite-plugin-pwa`), Tailwind con tokens `lombri-*`,
IndexedDB (`idb`). Backend (si `enviar_a_backend: true`): FastAPI + SQLAlchemy +
SQLite, CORS para el frontend.

---

## 🌱 Backend mínimo (solo si `enviar_a_backend: true`)
Una sola entidad **`intenciones`**:
- `POST /intenciones/` y `POST /sync` (upsert idempotente por `uuid`).
- Campos: `uuid, accion (vender|comprar), producto_id, cantidad, unidad,
  seguro (bool), nombre/telefono del productor si está disponible, estado, creado_en`.
- `GET /intenciones/` para que el coordinador (Diego) vea la lista.
- Validar producto y cantidad ≥ 0; respuestas Pydantic; errores claros en español.
Si `enviar_a_backend: false`, omite el backend: las intenciones quedan solo en el
teléfono y se muestra el contacto del coordinador.

---

## ▶️ Cómo correr
Genera `iniciar.bat` (Windows) e `iniciar.sh` que levanten backend (`:8000`, si
aplica) y frontend (`:3000`), creando la DB la primera vez. El `README.md` explica
los pasos, cómo editar `contenido/*.json`, y cómo probar el ciclo offline (avisar
sin red → reconectar → verificar que no se duplicó).

---

## ✅ Checklist de aceptación
- [ ] Las pantallas se arman leyendo `contenido/comercial.json` y `educacion.json`.
- [ ] Inicio muestra la oportunidad y la calculadora funciona solo con toques.
- [ ] Intención: vender/comprar los 4 productos, guarda offline, no duplica al sincronizar.
- [ ] Aprender muestra las lecciones; el audio lee en voz alta (si `audio: true`).
- [ ] Botones grandes, íconos, alto contraste; nada depende solo de leer.
- [ ] Todo abre y se usa **sin internet**; los avisos se sincronizan al haber señal.
- [ ] Marca y tipografías correctas; `iniciar.bat`/`iniciar.sh` + `README.md` listos.

---

### Notas para editar
- **Cambiar precios / estimado / productos:** edita `contenido/comercial.json`.
- **Cambiar o agregar lecciones:** edita `contenido/educacion.json`.
- **Apagar el envío al servidor (modo demo):** `intenciones.enviar_a_backend: false`.
- **Quitar el audio:** `audio: false`.
- **Más módulos ("Luego"):** agrégalos a `modulos` y describe el nuevo módulo aquí abajo.
