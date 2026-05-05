# 📋 Monitor Substitutos – Francés Primaria (Xunta de Galicia)

Monitoriza automáticamente la lista de substitutos de **Lingua estranxeira: Francés (Mestres / 597033)** de edu.xunta.gal cada 48 horas y te avisa por email si hay cambios.

---

## ⚙️ Configuración paso a paso

### 1. Crear el repositorio en GitHub

1. Ve a [github.com](https://github.com) e inicia sesión (o crea una cuenta gratis)
2. Haz clic en **"New repository"**
3. Ponle el nombre: `monitor-substitutos`
4. Marca **"Public"** (necesario para GitHub Pages gratis)
5. Haz clic en **"Create repository"**

### 2. Subir los archivos

Sube todos estos archivos al repositorio manteniendo la estructura:
```
monitor-substitutos/
├── check_lista.py
├── requirements.txt
├── .github/
│   └── workflows/
│       └── monitor.yml
└── docs/
    └── index.html
```

### 3. Configurar GitHub Pages

1. En tu repositorio, ve a **Settings → Pages**
2. En "Source", selecciona **"Deploy from a branch"**
3. En "Branch", selecciona **main** y carpeta **/docs**
4. Haz clic en **Save**
5. En unos minutos tendrás tu web en: `https://TU_USUARIO.github.io/monitor-substitutos`

### 4. Configurar el email (Gmail)

Necesitas una **"Contraseña de aplicación"** de Gmail (no tu contraseña normal):

1. Ve a [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)
2. En "Seleccionar app" elige **"Otra"** y escribe "Monitor Xunta"
3. Copia la contraseña de 16 caracteres que te genera

### 5. Añadir los secretos en GitHub

1. En tu repositorio ve a **Settings → Secrets and variables → Actions**
2. Haz clic en **"New repository secret"** y añade estos tres:

| Nombre | Valor |
|--------|-------|
| `GMAIL_USER` | tu_correo@gmail.com |
| `GMAIL_PASSWORD` | la contraseña de aplicación de 16 caracteres |
| `EMAIL_DESTINO` | el email donde quieres recibir los avisos |

### 6. Ejecutar por primera vez

1. Ve a la pestaña **Actions** de tu repositorio
2. Haz clic en **"Monitorizar Lista Substitutos"**
3. Haz clic en **"Run workflow"** → **"Run workflow"**
4. Espera ~1 minuto a que termine
5. Verás que se han creado los archivos `docs/data/lista_actual.json` y `docs/data/historial.json`

---

## 🔄 ¿Cuándo se ejecuta?

El script se ejecuta automáticamente **cada 2 días a las 8:00h** (hora española aproximadamente).

También puedes ejecutarlo manualmente en cualquier momento desde la pestaña **Actions**.

---

## 📧 ¿Cuándo recibiré un email?

Solo cuando haya cambios en la lista:
- Nuevas personas incorporadas
- Personas eliminadas de la lista
- Cambios en posición, estado de ocupado o renuncia

Si no hay cambios, no recibirás nada.

---

## 🌐 Ver la web

Una vez configurado, visita:
```
https://TU_USUARIO.github.io/monitor-substitutos
```

Verás la lista completa actualizada y el historial de todos los cambios detectados.
