import streamlit as st
import sqlite3
from datetime import datetime
from PIL import Image
from streamlit_drawable_canvas import st_canvas
import io


# =========================================================
# CONFIGURACIÓN
# =========================================================

st.set_page_config(
    page_title="IQ - Control de Equipos",
    page_icon="",
    layout="centered"
)

# INTERFAZ AZUL Y BLANCA
st.markdown("""
<style>
    .stApp {
        background-color: #FFFFFF;
    }

    h1, h2, h3 {
        color: #0057A8;
    }

    .stButton > button {
        background-color: #0057A8;
        color: white;
        border-radius: 8px;
        border: none;
        font-weight: bold;
    }

    .stButton > button:hover {
        background-color: #003F7D;
        color: white;
    }

    div[data-baseweb="tab"] {
        color: #0057A8;
    }

    .stRadio label {
        color: #0057A8;
        font-weight: bold;
    }

    hr {
        border-color: #0057A8;
    }
</style>
""", unsafe_allow_html=True)


# =========================================================
# BASE DE DATOS
# =========================================================

conexion = sqlite3.connect(
    "equipos.db",
    check_same_thread=False
)

cursor = conexion.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS movimientos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo TEXT NOT NULL,
    fecha TEXT NOT NULL,
    representante TEXT NOT NULL,
    equipo TEXT NOT NULL,
    serie TEXT NOT NULL,
    nombre_recibe TEXT NOT NULL,
    nombre_entrega TEXT NOT NULL,
    documento TEXT NOT NULL,
    firma BLOB
)
""")

conexion.commit()


# =========================================================
# FUNCIONES
# =========================================================

def equipo_dentro(serie):
    cursor.execute("""
        SELECT id
        FROM movimientos
        WHERE serie = ?
        AND tipo = 'INGRESO'
        AND id > COALESCE(
            (
                SELECT MAX(id)
                FROM movimientos
                WHERE serie = ?
                AND tipo = 'SALIDA'
            ), 0
        )
        ORDER BY id DESC
        LIMIT 1
    """, (serie, serie))

    return cursor.fetchone() is not None


def guardar_movimiento(
    tipo,
    representante,
    equipo,
    serie,
    recibe,
    entrega,
    documento,
    firma
):
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        INSERT INTO movimientos (
            tipo, fecha, representante, equipo, serie,
            nombre_recibe, nombre_entrega, documento, firma
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        tipo,
        fecha,
        representante,
        equipo,
        serie,
        recibe,
        entrega,
        documento,
        firma
    ))

    conexion.commit()


def convertir_firma(imagen):
    if imagen is None:
        return None

    buffer = io.BytesIO()
    imagen.save(buffer, format="PNG")
    return buffer.getvalue()


def eliminar_movimiento(id_movimiento):
    cursor.execute(
        "DELETE FROM movimientos WHERE id = ?",
        (id_movimiento,)
    )
    conexion.commit()


def obtener_firma(canvas):
    if canvas.image_data is None:
        return None

    imagen = Image.fromarray(
        canvas.image_data.astype("uint8")
    )

    return convertir_firma(imagen)


# =========================================================
# ENCABEZADO
# =========================================================

st.title("IQ")
st.subheader("Control de ingreso y salida de equipos")

st.divider()


# =========================================================
# MENÚ
# =========================================================

opcion = st.radio(
    "Seleccione una opción:",
    [
        "Ingreso de equipo",
        "Salida de equipo",
        "Historial"
    ],
    horizontal=True
)


# =========================================================
# INGRESO
# =========================================================

if opcion == "Ingreso de equipo":

    st.header("Ingreso de equipo")

    representante = st.text_input(
        "Representante del equipo"
    )

    equipo = st.text_input(
        "Equipo"
    )

    serie = st.text_input(
        "Número de serie"
    )

    recibe = st.text_input(
        "Nombre de quien recibe"
    )

    entrega = st.text_input(
        "Nombre de quien entrega"
    )

    documento = st.text_input(
        "Número de documento"
    )

    st.subheader("Firma")

    canvas = st_canvas(
        fill_color="rgba(255,255,255,0)",
        stroke_width=3,
        stroke_color="#000000",
        background_color="#FFFFFF",
        height=250,
        width=600,
        drawing_mode="freedraw",
        key="firma_ingreso"
    )

    if st.button(
        "Registrar ingreso",
        use_container_width=True
    ):

        if not representante or not equipo or not serie:
            st.error("Complete los datos del equipo.")

        elif not recibe or not entrega:
            st.error("Complete los nombres.")

        elif not documento:
            st.error("Ingrese el número de documento.")

        elif equipo_dentro(serie):
            st.error(
                f"El equipo con serie {serie} "
                "ya se encuentra dentro de la clínica."
            )

        elif canvas.image_data is None:
            st.error("Debe realizar la firma.")

        else:
            firma = obtener_firma(canvas)

            guardar_movimiento(
                "INGRESO",
                representante,
                equipo,
                serie,
                recibe,
                entrega,
                documento,
                firma
            )

            st.success(
                f"El equipo {equipo} "
                f"(serie {serie}) fue registrado correctamente."
            )


# =========================================================
# SALIDA
# =========================================================

elif opcion == "Salida de equipo":

    st.header("Salida de equipo")

    serie = st.text_input(
        "Número de serie del equipo"
    )

    if serie:

        cursor.execute("""
            SELECT equipo, representante
            FROM movimientos
            WHERE serie = ?
            AND tipo = 'INGRESO'
            AND id > COALESCE(
                (
                    SELECT MAX(id)
                    FROM movimientos
                    WHERE serie = ?
                    AND tipo = 'SALIDA'
                ), 0
            )
            ORDER BY id DESC
            LIMIT 1
        """, (serie, serie))

        resultado = cursor.fetchone()

        if resultado:

            equipo_actual, representante_actual = resultado

            st.info(
                f"Equipo encontrado: **{equipo_actual}**"
            )

            st.write(
                f"Representante: **{representante_actual}**"
            )

            entrega = st.text_input(
                "Nombre de quien entrega el equipo"
            )

            recibe = st.text_input(
                "Nombre de quien recibe el equipo"
            )

            documento = st.text_input(
                "Número de documento"
            )

            st.subheader("Firma")

            canvas = st_canvas(
                fill_color="rgba(255,255,255,0)",
                stroke_width=3,
                stroke_color="#000000",
                background_color="#FFFFFF",
                height=250,
                width=600,
                drawing_mode="freedraw",
                key="firma_salida"
            )

            if st.button(
                "Registrar salida",
                use_container_width=True
            ):

                if not entrega:
                    st.error(
                        "Ingrese el nombre de quien entrega."
                    )

                elif not recibe:
                    st.error(
                        "Ingrese el nombre de quien recibe."
                    )

                elif not documento:
                    st.error(
                        "Ingrese el número de documento."
                    )

                elif canvas.image_data is None:
                    st.error("Debe realizar la firma.")

                else:
                    firma = obtener_firma(canvas)

                    guardar_movimiento(
                        "SALIDA",
                        representante_actual,
                        equipo_actual,
                        serie,
                        recibe,
                        entrega,
                        documento,
                        firma
                    )

                    st.success(
                        f"El equipo {equipo_actual} "
                        "fue registrado como retirado."
                    )

        else:
            st.warning(
                "No se encontró un equipo dentro "
                "de la clínica con esa serie."
            )


# =========================================================
# HISTORIAL
# =========================================================

elif opcion == "Historial":

    st.header("Historial de movimientos")

    cursor.execute("""
        SELECT
            id,
            fecha,
            tipo,
            equipo,
            serie,
            representante,
            nombre_recibe,
            nombre_entrega
        FROM movimientos
        ORDER BY id DESC
    """)

    registros = cursor.fetchall()

    if registros:

        for registro in registros:

            (
                id_movimiento,
                fecha,
                tipo,
                equipo,
                serie,
                representante,
                recibe,
                entrega
            ) = registro

            with st.expander(
                f"{tipo} | {equipo} | {serie}"
            ):

                st.write(f"**Fecha:** {fecha}")
                st.write(
                    f"**Representante:** {representante}"
                )
                st.write(f"**Equipo:** {equipo}")
                st.write(f"**Serie:** {serie}")
                st.write(f"**Recibe:** {recibe}")
                st.write(f"**Entrega:** {entrega}")

                if st.button(
                    "Eliminar registro",
                    key=f"eliminar_{id_movimiento}",
                    use_container_width=True
                ):
                    eliminar_movimiento(id_movimiento)
                    st.rerun()

    else:
        st.info(
            "Todavía no existen movimientos registrados."
        )
