import streamlit as st
from app.login import mostrar_login
from app.db import get_estado_sync, update_estado_sync, run_query
import datetime
import pandas as pd
import plotly.express as px


def mostrar_main():
    st.set_page_config(page_title="Ocean datos", layout="wide")



    if "autenticado" not in st.session_state:
        st.session_state.autenticado = False

    if not st.session_state.autenticado:
        mostrar_login()
        st.stop()

    
    st.title("Visualización de datos - Ocean")


    if "sync_active" not in st.session_state or "last_synced_id" not in st.session_state:
        sync_active, last_id = get_estado_sync()
        st.session_state.sync_active = sync_active
        st.session_state.last_synced_id = last_id

    if st.session_state.get("rol") == "ADMINISTRADOR":

        if st.session_state.sync_active:
            if st.button("⏸ Pausar sincronización"):
                st.session_state.sync_active = False
                update_estado_sync(False, st.session_state.last_synced_id)
                st.rerun()
        else:
            if st.button("▶ Reanudar sincronización"):
                st.session_state.sync_active = True
                update_estado_sync(True, st.session_state.last_synced_id)
                st.rerun()

        st.write(f"Estado actual: {'🟢 Activo' if st.session_state.sync_active else '🔴 Pausado'}")


    # ===== Mapeo de tipos =====
    tipo_map = {1: "INGRESO", 2: "DESPACHO", 3: "SERVICIOS"}
    reverse_map = {v: k for k, v in tipo_map.items()}

    col1, col2, col3, col4 = st.columns([1, 1, 1.2, 1.5])
    with col1:
        tipo_nombre = st.selectbox("Tipo de registro:", options=tipo_map.values())
        tipo_valor = reverse_map[tipo_nombre]
    with col2:
        fecha_desde = st.date_input("Desde:", value=datetime.date.today())
    with col3:
        fecha_hasta = st.date_input("Hasta:", value=datetime.date.today())
    with col4:
        search_term = st.text_input("Buscar", placeholder="Vehículo, conductor, entidad, etc.")

    query = """
    SELECT 
        r.reg_consecutivo AS "Consecutivo",
        r.reg_tiquete AS "Tiquete",
        r.reg_fechaentrada AS "Fecha Entrada",
        r.reg_horaentrada AS "Hora Entrada",
        r.reg_fechasalida AS "Fecha Salida",
        r.reg_horasalida AS "Hora Salida",
        ve.vehi_placa AS "Vehiculo",
        tri.trai_placa AS "Trailer",
        co.conduct_nombre AS "Conductor",
        en.ent_nombre AS "Entidad",
        pr.prod_nombre AS "Producto",
        r.reg_cantidad AS "Cantidad",
        comp.comp_nombre AS "Comprador",
        tr.trans_nombre AS "Transportadora",
        r.reg_orden AS "Orden", 
        r.reg_precinto AS "Precinto",
        ori.ori_nombre AS "Origen",
        dest.dest_nombre AS "Destino",
        pat.pat_nombre AS "Patio",
        r.reg_pesobruto AS "Peso Bruto",
        r.reg_pesotara AS "Peso Tara",
        r.reg_pesoneto AS "Peso Neto",
        r.reg_observaciones AS "Observaciones"
    FROM registro r
    LEFT JOIN vehiculo ve ON r.reg_idvehiculo = ve.vehi_id
    LEFT JOIN trailer tri ON r.reg_idtrailer = tri.trai_id
    LEFT JOIN producto pr ON r.reg_idproducto = pr.prod_id
    LEFT JOIN conductor co ON r.reg_idconductor = co.conduct_id
    LEFT JOIN entidad en ON r.reg_identidad = en.ent_id
    LEFT JOIN comprador comp ON r.reg_idcomprador = comp.comp_id
    LEFT JOIN transportadora tr ON r.reg_idtransportadora = tr.trans_id
    LEFT JOIN origen ori ON r.reg_idorigen = ori.ori_id
    LEFT JOIN destino dest ON r.reg_iddestino = dest.dest_id
    LEFT JOIN patio pat ON r.reg_idpatio = pat.pat_id
    WHERE r.reg_fechasalida::date BETWEEN :desde AND :hasta
      AND r.reg_idtipo = :tipo
    """
    df = run_query(query, params={
        "desde": fecha_desde,
        "hasta": fecha_hasta,
        "tipo": tipo_valor
    })

    df = df.dropna(axis=1, how='all')  # primero columnas con solo NaN
    df = df.loc[:, (df != '').any(axis=0)]  

    if not df.empty:
        st.session_state.last_synced_id = int(df["Consecutivo"].max())
        update_estado_sync(st.session_state.sync_active, st.session_state.last_synced_id)

        if search_term:
            search_term = search_term.lower()
            df = df[df.apply(lambda row: row.astype(str).str.lower().str.contains(search_term).any(), axis=1)]

        if "Fecha Salida" in df.columns:
            df["Fecha Salida"] = pd.to_datetime(df["Fecha Salida"], errors="coerce")

        st.dataframe(df, use_container_width=True)

        if "Peso Neto" in df.columns and "Fecha Salida" in df.columns:
            df_peso_dia = df.groupby("Fecha Salida")["Peso Neto"].sum().reset_index()
            fig_peso = px.line(df_peso_dia, x="Fecha Salida", y="Peso Neto", title="Peso Neto total por día", markers=True)
            st.plotly_chart(fig_peso, use_container_width=True)


        if "Producto" in df.columns and "Cantidad" in df.columns:
            # Convierte "Cantidad" a numérico por seguridad
            df["Cantidad"] = pd.to_numeric(df["Cantidad"], errors="coerce").fillna(0)

            productos = (
                df.groupby("Producto")["Cantidad"]
                .sum()
                .reset_index()
                .sort_values("Cantidad", ascending=False)
            )
            productos = productos[productos["Cantidad"] > 0]

            if not productos.empty:
                fig_pie = px.pie(
                    productos,
                    values="Cantidad",
                    names="Producto",
                    title="Productos más vendidos (total periodo)",
                    hole=0.43
                )
                st.plotly_chart(fig_pie, use_container_width=True)
            else:
                st.info("No hay productos vendidos en el periodo seleccionado para mostrar el gráfico circular.")
        

        if "Comprador" in df.columns:
            compradores_frec = (
                df["Comprador"]
                .value_counts()
                .reset_index()
            )
            compradores_frec.columns = ["Comprador", "Frecuencia"]
            compradores_frec = compradores_frec[compradores_frec["Comprador"].notna() & (compradores_frec["Comprador"] != "")]
            top_compradores = compradores_frec.head(10)  # Top 10

            if not top_compradores.empty:
                fig_bar = px.bar(
                    top_compradores,
                    x="Comprador",
                    y="Frecuencia",
                    title="Top 10 compradores por frecuencia de registros",
                    text_auto=True
                )
                fig_bar.update_layout(xaxis_tickangle=-35)
                st.plotly_chart(fig_bar, use_container_width=True)



    else:
        st.warning(f"No hay registros de tipo {tipo_nombre} entre {fecha_desde} y {fecha_hasta}.")
