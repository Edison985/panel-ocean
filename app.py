import streamlit as st
from app.login import mostrar_login
from app.main import mostrar_main

if "autenticado" not in st.session_state:
    st.session_state.autenticado = False

if not st.session_state.autenticado:
    mostrar_login()
else:
    # ====== Bienvenido + Salir totalmente a la derecha ======
    col1, col2, col3 = st.columns([7, 1, 0.5])
    with col1:
        st.write(f"Bienvenid@, {st.session_state.get('usuario', '')}")
    with col3:
        if st.button("Salir", key="salir_app"):
            for key in ["usuario", "rol", "autenticado"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()
    mostrar_main()
