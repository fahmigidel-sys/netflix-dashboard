import streamlit as st
import pandas as pd
import plotly.express as px # Library baru untuk grafik interaktif
from wordcloud import WordCloud # Library untuk awan kata
import matplotlib.pyplot as plt

# ==========================================
# 1. KONFIGURASI HALAMAN
# ==========================================
st.set_page_config(
    page_title="Netflix Pro Dashboard",
    page_icon="🎬",
    layout="wide"
)

# Custom CSS agar tampilan lebih rapi (menghilangkan padding atas)
st.markdown("""
<style>
    .block-container {
        padding-top: 1rem;
        padding-bottom: 0rem;
    }
</style>
""", unsafe_allow_html=True)

st.title("🎬 Netflix Content Analytics Dashboard")
st.markdown("Dashboard interaktif untuk menganalisis tren hiburan global.")

# ==========================================
# 2. LOAD DATA
# ==========================================
@st.cache_data
def load_data():
    df = pd.read_csv('netflix_titles.csv')
    df = df.dropna(subset=['date_added', 'country', 'rating']) # Hapus yang kosong
    df['date_added'] = pd.to_datetime(df['date_added'].str.strip())
    df['year_added'] = df['date_added'].dt.year
    df['primary_country'] = df['country'].apply(lambda x: x.split(',')[0])
    return df

df = load_data()

# ==========================================
# 3. SIDEBAR (FILTER PRO)
# ==========================================
st.sidebar.header("🎛️ Panel Kontrol")

# Filter 1: Tipe Konten
selected_type = st.sidebar.multiselect(
    "Pilih Tipe:",
    options=df['type'].unique(),
    default=df['type'].unique()
)

# Filter 2: Slider Tahun (Range)
min_year = int(df['year_added'].min())
max_year = int(df['year_added'].max())

selected_years = st.sidebar.slider(
    "Rentang Tahun Rilis:",
    min_value=min_year,
    max_value=max_year,
    value=(2010, 2021) # Default range
)

# Filter 3: Negara (Dropdown)
all_countries = sorted(df['primary_country'].unique())
selected_country = st.sidebar.multiselect(
    "Pilih Negara (Opsional):",
    options=all_countries,
    default=None # Default kosong berarti semua negara
)

# --- LOGIKA FILTER ---
df_filtered = df[
    (df['type'].isin(selected_type)) &
    (df['year_added'] >= selected_years[0]) &
    (df['year_added'] <= selected_years[1])
]

if selected_country:
    df_filtered = df_filtered[df_filtered['primary_country'].isin(selected_country)]

# ==========================================
# 4. KPI METRICS (KARTU ANGKA)
# ==========================================
# Hitung angka-angka penting
total_titles = len(df_filtered)
total_movies = len(df_filtered[df_filtered['type'] == 'Movie'])
total_tv = len(df_filtered[df_filtered['type'] == 'TV Show'])
top_country = df_filtered['primary_country'].mode()[0] if not df_filtered.empty else "-"

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Judul", total_titles, "juduls")
col2.metric("Total Movies", total_movies, "film")
col3.metric("Total TV Shows", total_tv, "series")
col4.metric("Dominasi Negara", top_country)

st.markdown("---")

# ==========================================
# 5. TABS LAYOUT (BIAR RAPI)
# ==========================================
tab1, tab2, tab3 = st.tabs(["📊 Analisis Tren", "🌍 Peta & Rating", "🔍 Cari Film"])

with tab1:
    # --- GRAFIK 1: AREA CHART (PLOTLY) ---
    st.subheader("Tren Pertumbuhan Konten (Interaktif)")
    trend_data = df_filtered.groupby(['year_added', 'type']).size().reset_index(name='count')
    
    # Menggunakan Plotly (Bisa di-hover!)
    fig_trend = px.area(trend_data, x='year_added', y='count', color='type', 
                        title="Pertumbuhan Jumlah Konten per Tahun",
                        labels={'count': 'Jumlah Konten', 'year_added': 'Tahun'},
                        color_discrete_map={'Movie': '#E50914', 'TV Show': '#000000'})
    st.plotly_chart(fig_trend, use_container_width=True)

    # --- GRAFIK 2: PIE CHART (PLOTLY) ---
    col_a, col_b = st.columns([1, 2])
    with col_a:
        st.subheader("Proporsi Tipe")
        fig_pie = px.pie(df_filtered, names='type', 
                         color='type',
                         color_discrete_map={'Movie': '#E50914', 'TV Show': '#221F1F'},
                         hole=0.4) # Donut chart
        st.plotly_chart(fig_pie, use_container_width=True)
    
    with col_b:
         # --- GRAFIK 3: TOP GENRES (BAR CHART) ---
        st.subheader("Top 10 Genre Terpopuler")
        # Teknik memecah genre yang dipisah koma
        genres = df_filtered['listed_in'].str.split(', ', expand=True).stack().value_counts().head(10)
        fig_genre = px.bar(genres, x=genres.values, y=genres.index, orientation='h',
                           labels={'x': 'Jumlah', 'index': 'Genre'},
                           color=genres.values, color_continuous_scale='Reds')
        # Balik urutan agar yang terbanyak di atas
        fig_genre.update_layout(yaxis=dict(autorange="reversed")) 
        st.plotly_chart(fig_genre, use_container_width=True)

with tab2:
    col_c, col_d = st.columns(2)
    
    with col_c:
        st.subheader("Top 10 Negara Produsen")
        top_countries = df_filtered['primary_country'].value_counts().head(10)
        fig_country = px.bar(x=top_countries.index, y=top_countries.values,
                             labels={'x': 'Negara', 'y': 'Jumlah'},
                             color=top_countries.values, color_continuous_scale='Viridis')
        st.plotly_chart(fig_country, use_container_width=True)
        
    with col_d:
        st.subheader("Distribusi Rating Umur")
        rating_order = df_filtered['rating'].value_counts().index
        fig_rating = px.histogram(df_filtered, x='rating', color='type', 
                                  category_orders={'rating': rating_order},
                                  color_discrete_map={'Movie': '#E50914', 'TV Show': '#221F1F'},
                                  barmode='group')
        st.plotly_chart(fig_rating, use_container_width=True)

    # --- WORD CLOUD (KECE NI!) ---
    st.subheader("☁️ Word Cloud: Kata Paling Sering Muncul di Judul")
    if not df_filtered.empty:
        text = " ".join(title for title in df_filtered['title'])
        # Buat WordCloud
        wordcloud = WordCloud(width=800, height=400, background_color='black', colormap='Reds').generate(text)
        
        # Tampilkan pakai Matplotlib karena WordCloud itu gambar
        fig_wc, ax = plt.subplots(figsize=(10, 5))
        ax.imshow(wordcloud, interpolation='bilinear')
        ax.axis("off")
        st.pyplot(fig_wc)
    else:
        st.warning("Data kosong, tidak bisa membuat Word Cloud.")

with tab3:
    st.subheader("Pencarian Database Netflix")
    search_term = st.text_input("Cari Judul Film / Artis:", "")
    
    if search_term:
        # Cari di kolom Title, Cast, atau Description
        result = df_filtered[
            df_filtered['title'].str.contains(search_term, case=False) | 
            df_filtered['cast'].str.contains(search_term, case=False, na=False)
        ]
        st.write(f"Ditemukan **{len(result)}** hasil:")
        st.dataframe(result[['title', 'type', 'country', 'release_year', 'description']])
    else:
        st.dataframe(df_filtered.head(50))