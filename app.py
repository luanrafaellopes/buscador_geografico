import streamlit as st
import pandas as pd
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
import io
import os
import requests
import time

# =====================================================================
# CONFIGURAÇÃO E ESTILO
# =====================================================================
st.set_page_config(
    page_title="Buscador Geográfico IBGE + Censo 2022",
    page_icon="🗺️",
    layout="wide"
)

st.markdown("""
    <style>
    .main { background-color: #f5f7f9; }
    .stDataFrame { border-radius: 10px; }
    </style>
    """, unsafe_allow_html=True)

# =====================================================================
# LÓGICA DE DADOS (API IBGE)
# =====================================================================


@st.cache_data(ttl=86400)  # Cache de 24 horas para os dados da API
def buscar_populacao_censo_2022():
    """
    Procura a população residente do Censo 2022 via API SIDRA do IBGE
    para todos os municípios brasileiros (Nível Territorial 6).
    """
    try:
        # Endpoint da API SIDRA: Agregado 4714 (Censo 2022), Variável 93 (População residente)
        url = "https://servicodados.ibge.gov.br/api/v3/agregados/4714/periodos/2022/variaveis/93?localidades=N6[all]"
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()

        # O IBGE retorna uma estrutura em árvore. Vamos extrair os resultados:
        resultados = data[0]['resultados'][0]['series']

        # Criar um dicionário mapeando Código IBGE -> População
        pop_map = {}
        for item in resultados:
            cod_municipio = int(item['localidade']['id'])
            valor_pop = int(item['serie']['2022'])
            pop_map[cod_municipio] = valor_pop

        return pop_map
    except Exception as e:
        st.error(
            f"Não foi possível obter dados de população em tempo real: {e}")
        return {}


@st.cache_data
def carregar_dados_completos():
    """Lê os CSVs locais e funde com os dados da API de população."""
    arquivo_municipios = "municipios.csv"
    arquivo_estados = "estados.csv"

    if not os.path.exists(arquivo_municipios) or not os.path.exists(arquivo_estados):
        st.error("⚠️ Ficheiros CSV não encontrados na pasta.")
        return None

    try:
        # 1. Carregar CSVs Locais
        df_mun = pd.read_csv(arquivo_municipios)
        df_est = pd.read_csv(arquivo_estados)

        # 2. Merge para Siglas de Estado
        df_est_map = df_est[['codigo_uf', 'uf']]
        df = pd.merge(df_mun, df_est_map, on='codigo_uf')
        df = df.rename(columns={'nome': 'nome_municipio'})

        # 3. Integrar População da API
        with st.spinner("A consultar Censo 2022 via API do IBGE..."):
            pop_data = buscar_populacao_censo_2022()

            if pop_data:
                # Mapeia a população usando o codigo_ibge como chave
                df['populacao'] = df['codigo_ibge'].map(pop_data)
                # Municípios novos ou sem dados ficam com 0
                df['populacao'] = df['populacao'].fillna(0).astype(int)
            else:
                df['populacao'] = 0

        return df.dropna(subset=['latitude', 'longitude'])
    except Exception as e:
        st.error(f"Erro no processamento de dados: {e}")
        return None


def calcular_busca(df_base, cidade, uf, raio_km):
    """Geocodificação e cálculo de raio geodésico com tratamento de timeout."""
    try:
        # Aumentamos o timeout para 10 segundos e mudamos o user_agent
        geolocator = Nominatim(
            user_agent="geobuscador_ibge_luan_v3", timeout=10)
        query = f"{cidade}, {uf}, Brasil"

        # Implementação de Retry (tentativas) para evitar erros de rede/timeout
        local = None
        for tentativa in range(3):
            try:
                local = geolocator.geocode(query)
                break  # Se conseguir, sai do loop
            except Exception:
                if tentativa < 2:
                    time.sleep(2)  # Espera 2 segundos antes de tentar de novo
                continue

        if not local:
            return None, None, f"Cidade '{query}' não encontrada ou o serviço de mapas está instável."

        ponto_origem = (local.latitude, local.longitude)

        df_res = df_base.copy()

        def dist(linha):
            return geodesic(ponto_origem, (linha['latitude'], linha['longitude'])).kilometers

        df_res['distancia_km'] = df_res.apply(dist, axis=1)
        df_res = df_res[
            (df_res['distancia_km'] <= raio_km) & (
                df_res['distancia_km'] > 0.05)
        ].sort_values(by='distancia_km')

        return df_res, ponto_origem, None
    except Exception as e:
        return None, None, f"Erro inesperado: {str(e)}"

# =====================================================================
# UTILITÁRIOS
# =====================================================================


@st.cache_data
def to_excel(df):
    df_copy = df.copy()
    if 'distancia_km' in df_copy.columns:
        df_copy['distancia_km'] = df_copy['distancia_km'].round(2)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_copy.to_excel(writer, index=False, sheet_name='Busca_IBGE')
    return output.getvalue()

# =====================================================================
# INTERFACE (UI)
# =====================================================================


st.title("🗺️ Buscador Geográfico + População Censo 2022")
st.caption(
    "Dados de localização do IBGE cruzados com população em tempo real via API SIDRA.")

df_base = carregar_dados_completos()

if df_base is not None:
    with st.sidebar:
        st.header("📍 Parâmetros")
        cidade_in = st.text_input("Cidade de Origem", "Pouso Alegre")
        estado_in = st.text_input("UF", "MG", max_chars=2).upper()
        raio_in = st.number_input("Raio (km)", min_value=1, value=100)

        executar = st.button("🚀 Pesquisar Municípios",
                             type="primary", use_container_width=True)

        st.markdown("---")
        st.markdown(
            "Desenvolvido por: [Luan R.](https://www.linkedin.com/in/luanrafaellopes/)")

    if executar:
        with st.spinner("A localizar cidade e calcular distâncias geodésicas..."):
            res, coords, erro = calcular_busca(
                df_base, cidade_in, estado_in, raio_in)

        if erro:
            st.error(erro)
        elif res.empty:
            st.warning("Nenhum município vizinho encontrado neste raio.")
        else:
            st.success(
                f"Encontrados {len(res)} municípios no raio de {raio_in}km.")

            # Exportação
            cols_export = ['codigo_ibge', 'nome_municipio', 'uf',
                           'populacao', 'distancia_km', 'latitude', 'longitude']
            st.download_button(
                "📥 Baixar Relatório Completo (.xlsx)",
                data=to_excel(res[cols_export]),
                file_name=f"raio_{raio_in}km_{cidade_in.lower()}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            tab1, tab2 = st.tabs(["📊 Dados Detalhados", "📍 Mapa Interativo"])

            with tab1:
                # Configuração de colunas para exibição elegante
                st.dataframe(
                    res[['codigo_ibge', 'nome_municipio', 'uf', 'populacao',
                        'distancia_km']].set_index('codigo_ibge'),
                    use_container_width=True,
                    column_config={
                        "populacao": st.column_config.NumberColumn("População (Censo 2022)", format="%d"),
                        "distancia_km": st.column_config.NumberColumn("Distância (km)", format="%.2f")
                    }
                )

                # Métrica rápida
                pop_total = res['populacao'].sum()
                st.metric("População Total Impactada no Raio",
                          f"{pop_total:,}".replace(",", "."))

            with tab2:
                st.map(res)
    else:
        st.info("Define o ponto de origem e o raio na barra lateral para começar.")
