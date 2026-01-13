import streamlit as st
import pandas as pd
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
import io
import os

# =====================================================================
# CONFIGURAÇÃO E ESTILO
# =====================================================================
st.set_page_config(
    page_title="Buscador Geográfico IBGE",
    page_icon="🗺️",
    layout="wide"
)

# Estilo CSS para melhorar a legibilidade
st.markdown("""
    <style>
    .main {
        background-color: #f5f7f9;
    }
    .stDataFrame {
        border-radius: 10px;
    }
    </style>
    """, unsafe_allow_html=True)

# =====================================================================
# LÓGICA DE NEGÓCIO (Anteriormente no main.py)
# =====================================================================


@st.cache_data
def carregar_dados_ibge():
    """Carrega os dados dos municípios e estados dos CSVs locais."""
    arquivo_municipios = "municipios.csv"
    arquivo_estados = "estados.csv"

    if not os.path.exists(arquivo_municipios) or not os.path.exists(arquivo_estados):
        st.error(
            f"⚠️ Erro: Arquivos '{arquivo_municipios}' ou '{arquivo_estados}' não encontrados em: {os.getcwd()}")
        st.info(
            "Certifique-se de que os arquivos CSV estão na mesma pasta que este app.py.")
        return None

    try:
        df_mun = pd.read_csv(arquivo_municipios)
        df_est = pd.read_csv(arquivo_estados)

        # Merge para obter a sigla UF
        df_est_map = df_est[['codigo_uf', 'uf']]
        df = pd.merge(df_mun, df_est_map, on='codigo_uf')
        df = df.rename(columns={'nome': 'nome_municipio'})
        return df.dropna(subset=['latitude', 'longitude'])
    except Exception as e:
        st.error(f"Erro ao processar dados: {e}")
        return None


def processar_busca(df_base, cidade, uf, raio_km):
    """Executa a geocodificação e o cálculo de distância geodésica."""
    try:
        # User_agent personalizado para evitar bloqueios no Nominatim
        geolocator = Nominatim(user_agent="buscador_geografico_luan_app")
        query = f"{cidade}, {uf}, Brasil"
        local = geolocator.geocode(query)

        if not local:
            return None, None, f"Cidade '{query}' não encontrada. Verifique a grafia."

        ponto_origem = (local.latitude, local.longitude)
    except Exception as e:
        return None, None, f"Erro de conexão com o serviço de mapas: {e}"

    # Cálculo da distância (Linha Reta / Geodésica)
    df_res = df_base.copy()

    def calc_dist(linha):
        ponto_dest = (linha['latitude'], linha['longitude'])
        # Retorna em quilômetros usando o elipsoide de referência (precisão máxima)
        return geodesic(ponto_origem, ponto_dest).kilometers

    df_res['distancia_km'] = df_res.apply(calc_dist, axis=1)

    # Filtragem pelo raio e remoção da cidade de origem do resultado
    df_res = df_res[
        (df_res['distancia_km'] <= raio_km) &
        # Margem pequena para excluir a própria origem
        (df_res['distancia_km'] > 0.05)
    ].sort_values(by='distancia_km')

    return df_res, ponto_origem, None

# =====================================================================
# UTILITÁRIOS DE INTERFACE
# =====================================================================


@st.cache_data
def converter_para_excel(df):
    """Prepara o DataFrame para download em formato Excel."""
    df_xlsx = df.copy()
    if 'distancia_km' in df_xlsx.columns:
        # Arredondamento para garantir compatibilidade numérica no Excel brasileiro
        df_xlsx['distancia_km'] = df_xlsx['distancia_km'].round(2)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_xlsx.to_excel(writer, index=False, sheet_name='Resultados Raio')
    return output.getvalue()

# =====================================================================
# INTERFACE DO USUÁRIO (UI)
# =====================================================================


st.title("🗺️ Buscador de Municípios por Raio")
st.caption(
    "Cálculo de distância geodésica (linha reta) baseado em dados oficiais do IBGE.")

df_base = carregar_dados_ibge()

if df_base is not None:
    # Sidebar
    with st.sidebar:
        st.header("📍 Configurações")
        cidade_input = st.text_input("Cidade de Origem", "Pouso Alegre")
        estado_input = st.text_input("UF (Sigla)", "MG", max_chars=2).upper()
        raio_input = st.number_input(
            "Raio da Busca (km)", min_value=1, value=100)

        st.info("Nota: O cálculo utiliza a distância geodésica (linha reta), que pode diferir da distância rodoviária.")

        buscar = st.button("🔍 Realizar Busca", type="primary",
                           use_container_width=True)

        st.markdown("---")
        st.markdown(
            "Desenvolvido por: [Luan R.](https://www.linkedin.com/in/luanrafaellopes/)",
            unsafe_allow_html=True
        )

    # Área Principal de Resultados
    if buscar:
        if not cidade_input or not estado_input:
            st.warning("Preencha os campos de Cidade e UF na barra lateral.")
        else:
            with st.spinner(f"Calculando municípios num raio de {raio_input}km..."):
                resultados, coords, erro = processar_busca(
                    df_base, cidade_input, estado_input, raio_input)

            if erro:
                st.error(erro)
            elif resultados.empty:
                st.warning(
                    f"Nenhum município encontrado no raio de {raio_input}km ao redor de {cidade_input}.")
            else:
                st.success(
                    f"Encontrados {len(resultados)} municípios próximos!")

                # Resumo das Coordenadas de Origem
                st.write(
                    f"**Coordenadas de Origem:** Latitude {coords[0]:.4f}, Longitude {coords[1]:.4f}")

                # Botão de Download
                cols_export = ['codigo_ibge', 'nome_municipio',
                               'uf', 'distancia_km', 'latitude', 'longitude']
                xlsx_data = converter_para_excel(resultados[cols_export])

                st.download_button(
                    label="📥 Baixar Resultados em Excel (.xlsx)",
                    data=xlsx_data,
                    file_name=f"raio_{raio_input}km_{cidade_input.lower()}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )

                # Abas para organização visual
                tab_mapa, tab_lista = st.tabs(
                    ["📍 Visualização no Mapa", "📊 Tabela Detalhada"])

                with tab_mapa:
                    st.map(resultados)

                with tab_lista:
                    disp_cols = ['codigo_ibge',
                                 'nome_municipio', 'uf', 'distancia_km']
                    st.dataframe(
                        resultados[disp_cols].set_index('codigo_ibge'),
                        use_container_width=True
                    )
    else:
        # Mensagem de Boas-vindas/Instrução
        st.info("Aguardando parâmetros. Configure a cidade e o raio na barra lateral e clique em 'Realizar Busca'.")
