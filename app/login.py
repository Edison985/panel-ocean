import streamlit as st
from app.db import verificar_usuario

def mostrar_login():
    # Fondo blanco
    st.markdown("""
        <style>

        .login-title {
            text-align: center;
            margin-bottom: 1.3em;
            margin-top: 1.1em;
            font-size: 1.40em;
            font-weight: 700;
            letter-spacing: 0.02em;
        }
        </style>
    """, unsafe_allow_html=True)

    st.markdown('<div class="login-title">Iniciar sesión</div>', unsafe_allow_html=True)

    usuario = st.text_input("Usuario")
    password = st.text_input("Contraseña", type="password")
    login_btn = st.button("Ingresar")

    if login_btn:
        rol_num = verificar_usuario(usuario, password)
        ROL_MAP = {1: "ADMINISTRADOR", 2: "USUARIO", 3: "VISITANTE"}
        if rol_num:
            rol = ROL_MAP.get(rol_num, "DESCONOCIDO")
            st.session_state["usuario"] = usuario
            st.session_state["rol"] = rol
            st.session_state.autenticado = True
            st.rerun()
        else:
            st.error("Usuario o contraseña incorrectos")
