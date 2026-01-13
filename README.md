# 🗺️ Buscador Geográfico IBGE + Censo 2022

![Python]
![Streamlit]
![IBGE]

Uma ferramenta interativa de análise geoespacial que cruza localizações oficiais do IBGE com dados demográficos em tempo real do **Censo 2022**. Ideal para estudos de mercado, logística e análises demográficas baseadas em raios de cobertura.

---

## 🌟 Funcionalidades

* **Geocodificação de Alta Precisão:** Integração com o serviço Nominatim para converter endereços em coordenadas lat/long.
* **Dados em Tempo Real:** Conexão direta com a **API SIDRA (IBGE)** para obter a população residente mais recente (Agregado 4714).
* **Cálculo Geodésico:** Utiliza a biblioteca `geopy` para medir distâncias considerando a curvatura
* **Mapa Interativo:** Visualização espacial dos municípios encontrados diretamente na interface do Streamlit.
* **Relatórios em Excel:** Exportação completa de dados com tratamento de formatação para o padrão brasileiro.
* **Métricas Agregadas:** Cálculo automático da população total impactada dentro do raio de busca definido.

---

## 🛠️ Tecnologias e Bibliotecas

O projeto foi construído utilizando o ecossistema moderno de Ciência de Dados em Python:

| Tecnologia | Descrição |
| :--- | :--- |
| **Streamlit** | Framework para a interface web interativa. |
| **Pandas** | Manipulação e tratamento de grandes volumes de dados. |
| **Geopy** | Cálculos geodésicos e integração com Nominatim. |
| **Requests** | Consumo e tratamento de dados da API SIDRA. |
| **Openpyxl** | Motor para geração e formatação de ficheiros Excel. |

---

## ⚙️ Instalação e Configuração

### 1. Pré-requisitos
Certifique-se de que possui os arquivos de suporte na pasta raiz do projeto:
* `municipios.csv` (Base de coordenadas oficiais)
* `estados.csv` (Dicionário de UFs e códigos IBGE)

### 2. Instalar Dependências
Recomenda-se o uso de um ambiente virtual (`venv` ou `conda`):

```bash
pip install streamlit pandas geopy requests openpyxl

---
## 👤 Desenvolvido por
* **[Luan R.](https://www.linkedin.com/in/luanrafaellopes/)**