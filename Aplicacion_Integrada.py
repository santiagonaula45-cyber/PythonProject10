import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(page_title="Análisis Estructural: Vigas y Cerchas", layout="wide")

st.title("Calculadora Estructural: Vigas y Cerchas Isostáticas")
st.markdown("Aplicación desarrollada en Python y Streamlit basada en modelos de equilibrio estático.")

# Creación de los dos apartados principales
tab_vigas, tab_cerchas = st.tabs(["1. Vigas Simplemente Apoyadas", "2. Cerchas Planas (Método de Nodos)"])

# ==============================================================================
# APARTADO 1: VIGAS SIMPLEMENTE APOYADAS
# ==============================================================================
with tab_vigas:
    st.header("Análisis de Reacciones y Equilibrio Estático en Vigas")

    col_izq, col_der = st.columns([1.2, 1])

    with col_izq:
        st.subheader("Entrada de Datos y Parámetros Base")
        c1, c2 = st.columns(2)
        L = c1.number_input("Luz de la viga L (m)", value=1000.0, step=1.0)
        tol = c2.number_input("Tolerancia de equilibrio (tol)", value=0.001, format="%.4f")

        st.markdown("**Tabla de Cargas Aplicadas** *(Signo negativo indica carga hacia abajo)*")
        df_cargas_default = pd.DataFrame([
            {"tipo": "PUNTUAL", "magnitud_N": -20.0, "X_INICIO_m": 5.0, "X_FIN_m": 50.0},
            {"tipo": "DISTRIBUIDA", "magnitud_N": -10.0, "X_INICIO_m": 0.1, "X_FIN_m": 1000.0},
        ])

        df_cargas = st.data_editor(
            df_cargas_default,
            num_rows="dynamic",
            use_container_width=True,
            column_config={
                "tipo": st.column_config.SelectboxColumn("Tipo de Carga", options=["PUNTUAL", "DISTRIBUIDA"], required=True),
                "magnitud_N": st.column_config.NumberColumn("Magnitud (N o N/m)", required=True),
                "X_INICIO_m": st.column_config.NumberColumn("X Inicio (m)", required=True),
                "X_FIN_m": st.column_config.NumberColumn("X Fin (m)", required=True),
            },
            key="editor_vigas"
        )

    # Validación geométrica y acumulación de cargas
    error_geom = 0
    msg_geom = "Datos Geométricos Válidos"
    Fx_cargas = 0.0
    Fy_cargas = 0.0
    MA_cargas = 0.0

    if L <= 0:
        error_geom = 1
        msg_geom = "ERROR: LUZ NEGATIVA O MENOR A CERO"

    if error_geom == 0:
        for _, row in df_cargas.iterrows():
            tipo = str(row["tipo"]).strip().upper()
            mag = float(row["magnitud_N"])
            xi = float(row["X_INICIO_m"])
            xf = float(row["X_FIN_m"])

            if tipo == "PUNTUAL":
                if (xi < 0) or (xi > L) or ((xf != 0) and ((xf < 0) or (xf > L))):
                    error_geom = 1
                    msg_geom = "ERROR: PUNTUAL FUERA DE [0, L]"
                    break
                Fy_cargas += mag
                MA_cargas += mag * xi

            elif tipo == "DISTRIBUIDA":
                if xf < xi:
                    error_geom = 1
                    msg_geom = "ERROR: DISTRIBUIDA CON INTERVALO INVERTIDO"
                    break
                if (xi < 0) or (xf > L):
                    error_geom = 1
                    msg_geom = "ERROR: DISTRIBUIDA FUERA DE [0, L]"
                    break
                long_q = xf - xi
                Feq = mag * long_q
                xc = (xi + xf) / 2.0
                Fy_cargas += Feq
                MA_cargas += Feq * xc

    with col_der:
        st.subheader("Resultados y Verificación")
        if error_geom == 0:
            st.success(f"**Diagnóstico Geométrico:** {msg_geom}")

            R_Ax = -Fx_cargas
            R_By = -MA_cargas / L
            R_Ay = -Fy_cargas - R_By

            sum_Fx = R_Ax + Fx_cargas
            sum_Fy = R_Ay + R_By + Fy_cargas
            sum_MA = MA_cargas + R_By * L

            if abs(sum_Fx) <= tol and abs(sum_Fy) <= tol and abs(sum_MA) <= tol:
                validacion = "EQUILIBRIO VERIFICADO (DENTRO DE TOLERANCIA)"
                st.info(f"**Estado:** {validacion}")
            else:
                validacion = "ERROR DE EQUILIBRIO (Fuera de tolerancia)"
                st.error(f"**Estado:** {validacion}")

            df_res_viga = pd.DataFrame({
                "Reacción": ["RAx", "RAy", "RBy"],
                "Valor": [round(R_Ax, 4), round(R_Ay, 4), round(R_By, 4)],
                "Unidad": ["N", "N", "N"]
            })
            st.table(df_res_viga)

            with st.expander("Ver sumatorias residuales de comprobación"):
                st.write(f"- $\\Sigma F_x = {sum_Fx:.6f}\\text{{ N}}$")
                st.write(f"- $\\Sigma F_y = {sum_Fy:.6f}\\text{{ N}}$")
                st.write(f"- $\\Sigma M_A = {sum_MA:.6f}\\text{{ N·m}}$")
        else:
            st.error(f"**Diagnóstico Geométrico:** {msg_geom}")
            st.warning("NO SE PUEDE REALIZAR EL CÁLCULO: ERROR GEOMÉTRICO")
            df_res_viga = pd.DataFrame({
                "Reacción": ["RAx", "RAy", "RBy"],
                "Valor": ["No aplica", "No aplica", "No aplica"],
                "Unidad": ["N", "N", "N"]
            })
            st.table(df_res_viga)

    # Esquema gráfico de la viga
    if error_geom == 0:
        st.subheader("Esquema de Cargas y Reacciones")
        fig_v, ax_v = plt.subplots(figsize=(10, 3))
        ax_v.plot([0, L], [0, 0], color="black", linewidth=4, label="Viga")
        ax_v.plot(0, -0.05, marker="^", markersize=12, color="green", label=f"Apoyo A (RAy={R_Ay:.2f} N)")
        ax_v.plot(L, -0.05, marker="o", markersize=10, color="blue", label=f"Apoyo B (RBy={R_By:.2f} N)")

        for _, row in df_cargas.iterrows():
            tipo = str(row["tipo"]).strip().upper()
            mag = float(row["magnitud_N"])
            xi = float(row["X_INICIO_m"])
            xf = float(row["X_FIN_m"])
            if tipo == "PUNTUAL" and mag != 0:
                dir_y = 0.25 if mag < 0 else -0.25
                ax_v.annotate("", xy=(xi, 0), xytext=(xi, dir_y),
                              arrowprops=dict(arrowstyle="->", color="red", lw=2))
                ax_v.text(xi, dir_y * 1.1, f"{mag} N", color="red", ha="center", fontsize=8)
            elif tipo == "DISTRIBUIDA" and mag != 0:
                rect_y = 0.15 if mag < 0 else -0.15
                ax_v.fill_between([xi, xf], 0, rect_y, color="orange", alpha=0.35)
                ax_v.text((xi + xf) / 2, rect_y * 1.15, f"q={mag} N/m", color="darkorange", ha="center", fontsize=8)

        ax_v.set_xlim(-0.08 * L, 1.08 * L)
        ax_v.set_ylim(-0.4, 0.4)
        ax_v.set_yticks([])
        ax_v.set_xlabel("Posición X (m)")
        ax_v.legend(loc="upper right", fontsize=8)
        ax_v.grid(True, linestyle="--", alpha=0.4)
        st.pyplot(fig_v)


# ==============================================================================
# APARTADO 2: CERCHAS PLANAS
# ==============================================================================
with tab_cerchas:
    st.header("Análisis de Cerchas Planas Isostáticas")

    col_nodos, col_barras = st.columns([1.4, 1])

    with col_nodos:
        st.subheader("1. Matriz de Nodos (N)")
        st.caption("Ap.x / Ap.y: 1 = Restringido, 0 = Libre. (Fijo: Ap.x=1 y Ap.y=1; Móvil: un solo 1).")
        df_nodos_default = pd.DataFrame([
            {"ND": 1, "X_m": 0.0,  "Y_m": 0.0, "Cx_N": 0.0,  "Cy_N": -8.0, "Ap_x": 0, "Ap_y": 0},
            {"ND": 2, "X_m": 3.0,  "Y_m": 4.0, "Cx_N": 25.0, "Cy_N": 0.0,  "Ap_x": 0, "Ap_y": 1},
            {"ND": 3, "X_m": 6.0,  "Y_m": 0.0, "Cx_N": 0.0,  "Cy_N": 25.0, "Ap_x": 1, "Ap_y": 1},
            {"ND": 4, "X_m": 9.0,  "Y_m": 8.0, "Cx_N": 0.0,  "Cy_N": 0.0,  "Ap_x": 0, "Ap_y": 0},
            {"ND": 5, "X_m": 12.0, "Y_m": 0.0, "Cx_N": 5.0,  "Cy_N": 66.0, "Ap_x": 0, "Ap_y": 0},
            {"ND": 6, "X_m": 15.0, "Y_m": 4.0, "Cx_N": 0.0,  "Cy_N": 0.0,  "Ap_x": 0, "Ap_y": 0},
        ])
        df_nodos = st.data_editor(
            df_nodos_default,
            num_rows="dynamic",
            use_container_width=True,
            key="editor_nodos"
        )

    with col_barras:
        st.subheader("2. Matriz de Barras (B)")
        st.caption("Conectividad entre Nodo Inicial (NI) y Nodo Final (NF).")
        df_barras_default = pd.DataFrame([
            {"Barra": 1, "NI": 1, "NF": 2},
            {"Barra": 2, "NI": 2, "NF": 3},
            {"Barra": 3, "NI": 1, "NF": 3},
            {"Barra": 4, "NI": 3, "NF": 4},
            {"Barra": 5, "NI": 2, "NF": 4},
            {"Barra": 6, "NI": 4, "NF": 5},
            {"Barra": 7, "NI": 3, "NF": 5},
            {"Barra": 8, "NI": 4, "NF": 6},
            {"Barra": 9, "NI": 5, "NF": 6},
        ])
        df_barras = st.data_editor(
            df_barras_default,
            num_rows="dynamic",
            use_container_width=True,
            key="editor_barras"
        )

    # Cálculo de grado de hiperestaticidad (GH)
    j = len(df_nodos)
    m = len(df_barras)
    r = int(df_nodos["Ap_x"].sum() + df_nodos["Ap_y"].sum())
    GH = (m + r) - (2 * j)

    st.divider()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Nodos (j)", j)
    m2.metric("Barras (m)", m)
    m3.metric("Reacciones (r)", r)
    m4.metric("Grado Hiperestaticidad (GH)", GH)

    if GH == 0:
        estado = "Cercha isostática (GH = 0)"
        st.success(f"**Estado Estructural:** {estado}")
    elif GH > 0:
        estado = "No se puede resolver porque GH > 0 (Cercha hiperestática)"
        st.error(f"**Estado Estructural:** {estado}")
    else:
        estado = "No se puede resolver porque GH < 0 (Cercha hipostática / mecanismo)"
        st.error(f"**Estado Estructural:** {estado}")

    if GH == 0:
        # Identificación de apoyo fijo y apoyo móvil
        f_fijo = None
        f_mov = None
        for idx, row in df_nodos.iterrows():
            ap_x = int(row["Ap_x"])
            ap_y = int(row["Ap_y"])
            if ap_x == 1 and ap_y == 1:
                f_fijo = idx
            elif ap_x == 1 or ap_y == 1:
                f_mov = idx

        # Mapeo de ID de nodo a índice 0-based
        nodo_a_idx = {int(row["ND"]): idx for idx, row in df_nodos.iterrows()}

        # Ensamblaje de matriz A (2j x (m + r)) y vector b (2j x 1)
        A = np.zeros((2 * j, m + r))
        b = np.zeros(2 * j)

        for p in range(j):
            b[2 * p] = -float(df_nodos.loc[p, "Cx_N"])
            b[2 * p + 1] = -float(df_nodos.loc[p, "Cy_N"])

        error_conectividad = False
        for k in range(m):
            ni_id = int(df_barras.loc[k, "NI"])
            nf_id = int(df_barras.loc[k, "NF"])
            if ni_id not in nodo_a_idx or nf_id not in nodo_a_idx:
                error_conectividad = True
                break

            n1 = nodo_a_idx[ni_id]
            n2 = nodo_a_idx[nf_id]

            dx = float(df_nodos.loc[n2, "X_m"] - df_nodos.loc[n1, "X_m"])
            dy = float(df_nodos.loc[n2, "Y_m"] - df_nodos.loc[n1, "Y_m"])
            L_barra = np.hypot(dx, dy)

            if L_barra == 0:
                error_conectividad = True
                break

            cx = dx / L_barra
            cy = dy / L_barra

            A[2 * n1, k] = cx
            A[2 * n1 + 1, k] = cy
            A[2 * n2, k] = -cx
            A[2 * n2 + 1, k] = -cy

        # Columnas de reacciones en la matriz A
        col_reac = m
        for idx, row in df_nodos.iterrows():
            if int(row["Ap_x"]) == 1 and col_reac < m + r:
                A[2 * idx, col_reac] = 1.0
                col_reac += 1
            if int(row["Ap_y"]) == 1 and col_reac < m + r:
                A[2 * idx + 1, col_reac] = 1.0
                col_reac += 1

        if error_conectividad:
            st.error("Error en la numeración de nodos o barra con longitud cero.")
        else:
            try:
                F = np.linalg.solve(A, b)

                # Construcción de tabla de resultados de barras
                filas_res = []
                for k in range(m):
                    fuerza = F[k]
                    if fuerza > 0.001:
                        est_barra = "Tensión"
                    elif fuerza < -0.001:
                        est_barra = "Compresión"
                    else:
                        est_barra = "Cero"
                        fuerza = 0.0

                    filas_res.append({
                        "Barra": int(df_barras.loc[k, "Barra"]),
                        "Nodos": f"{int(df_barras.loc[k, 'NI'])} - {int(df_barras.loc[k, 'NF'])}",
                        "Fuerza (N)": round(fuerza, 4),
                        "Estado": est_barra
                    })

                df_res_cercha = pd.DataFrame(filas_res)

                col_res1, col_res2 = st.columns([1, 1.3])

                with col_res1:
                    st.subheader("Fuerzas Internas en Barras")
                    st.dataframe(df_res_cercha, use_container_width=True, hide_index=True)

                    st.subheader("Reacciones en los Apoyos")
                    reacciones_lista = []
                    c_idx = m
                    for idx, row in df_nodos.iterrows():
                        nd_id = int(row["ND"])
                        if int(row["Ap_x"]) == 1:
                            reacciones_lista.append({"Nodo": nd_id, "Reacción": f"Rx_{nd_id}", "Valor (N)": round(F[c_idx], 4)})
                            c_idx += 1
                        if int(row["Ap_y"]) == 1:
                            reacciones_lista.append({"Nodo": nd_id, "Reacción": f"Ry_{nd_id}", "Valor (N)": round(F[c_idx], 4)})
                            c_idx += 1
                    st.table(pd.DataFrame(reacciones_lista))

                with col_res2:
                    st.subheader("Gráfico de la Cercha")
                    fig_c, ax_c = plt.subplots(figsize=(8, 5))

                    colores_estado = {
                        "Tensión": "blue",
                        "Compresión": "red",
                        "Cero": "gray"
                    }

                    for k in range(m):
                        n1 = nodo_a_idx[int(df_barras.loc[k, "NI"])]
                        n2 = nodo_a_idx[int(df_barras.loc[k, "NF"])]
                        x_vals = [df_nodos.loc[n1, "X_m"], df_nodos.loc[n2, "X_m"]]
                        y_vals = [df_nodos.loc[n1, "Y_m"], df_nodos.loc[n2, "Y_m"]]
                        est_b = filas_res[k]["Estado"]
                        ax_c.plot(x_vals, y_vals, color=colores_estado[est_b], linewidth=2.5)
                        xm, ym = np.mean(x_vals), np.mean(y_vals)
                        ax_c.text(xm, ym, f"B{filas_res[k]['Barra']}", fontsize=8,
                                  bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.7))

                    # Dibujar nodos
                    ax_c.scatter(df_nodos["X_m"], df_nodos["Y_m"], color="black", zorder=5, s=40)
                    for idx, row in df_nodos.iterrows():
                        ax_c.text(row["X_m"], row["Y_m"] + 0.25, f"N{int(row['ND'])}",
                                  fontsize=9, fontweight="bold", ha="center")

                    # Leyenda manual
                    from matplotlib.lines import Line2D
                    leyenda_elementos = [
                        Line2D([0], [0], color="blue", lw=2.5, label="Tensión (+)"),
                        Line2D([0], [0], color="red", lw=2.5, label="Compresión (-)"),
                        Line2D([0], [0], color="gray", lw=2.5, label="Fuerza Cero (0)")
                    ]
                    ax_c.legend(handles=leyenda_elementos, loc="best")
                    ax_c.set_xlabel("X (m)")
                    ax_c.set_ylabel("Y (m)")
                    ax_c.set_aspect("equal", adjustable="datalim")
                    ax_c.grid(True, linestyle="--", alpha=0.4)
                    st.pyplot(fig_c)

            except np.linalg.LinAlgError:
                st.error("La matriz de equilibrio es singular (cercha geométricamente inestable). Revisa la disposición de barras y apoyos.")