
import os
import numpy as np
import time
import pandas as pd
import matplotlib.pyplot as plt
from collections import defaultdict
import logging

from playlist_generator.utils.cluster_utils import compute_embedding_and_clustering

# Setup logging
logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

# Import modularized logic
from playlist_generator.utils.camelot_utils import key_to_camelot, camelot_to_coords

# --- Caricamento dati ---
fp = "my_catalog.csv"
df = pd.read_csv(fp)

# Pulizia colonna key e bpm
df['BPM'] = pd.to_numeric(df['BPM'], errors='coerce')
df['key_raw'] = df['Key'].astype(str).str.strip()


# Applichiamo la conversione
df['camelot'] = df['key_raw'].apply(key_to_camelot)
coords = df['camelot'].apply(camelot_to_coords)
df[['camelot_num','camelot_mode','camelot_x','camelot_y']] = pd.DataFrame(coords.tolist(), index=df.index)


# --- Prepara features per embedding ---
# Useremo: bpm, camelot_x, camelot_y (le coordinate sul wheel) + one-hot genre
df['genre_for_feat'] = df['Genre'].fillna('Unknown').astype(str)
# --- Embedding & Clustering ---
df_embedding, labels = compute_embedding_and_clustering(df, genre_col='Genre', eps=5.0, min_samples=10)

# Strict Camelot-compatible playlist generation (consecutive tracks compatible, BPM range enforced)
bpm_tolerance = 3
min_size = 10
max_size = 20
camelot_playlists = []
used = set()

# Build lookup for code -> indices
code_to_idx = defaultdict(list)
for idx, row in df.iterrows():
    code = row['camelot']

    if pd.notna(code):
        code_to_idx[code].append(idx)

# Print distribution of tracks per Camelot code
import collections
camelot_counts = collections.Counter(df['camelot'].dropna())
logger.info("\nTracks per Camelot code:")
for code, count in sorted(camelot_counts.items()):
    logger.info(f"  {code}: {count}")

logger.info(f"Tracce totali: {len(df)}")
logger.info(f"Tracce con embedding calcolato: {len(df_embedding)}")
logger.info(f"Numero cluster DBSCAN (labeli): {len(set(labels)) - (1 if -1 in labels else 0)} (etichetta -1 = rumore)")

# Visualizzazione TSNE (2D) con BPM come dimensione marker e camelot come annotazione
plt.figure(figsize=(10,7))
plt.scatter(df_embedding['tsne_1'], df_embedding['tsne_2'], s=(df_embedding['BPM'].fillna(df_embedding['BPM'].median())-min(df_embedding['BPM'].dropna()))*0.5 + 10)
for _, r in df_embedding.sample(min(60, len(df_embedding)), random_state=1).iterrows():
    plt.annotate((str(r['camelot']) if pd.notna(r['camelot']) else ""), (r['tsne_1'], r['tsne_2']), fontsize=8)
plt.title("Distribuzione 2D delle tracce (TSNE). Dimensione marker ~ BPM. Annotazioni = Camelot code")
plt.xlabel("tsne_1")
plt.ylabel("tsne_2")
plt.tight_layout()
plt.savefig("tsne_plot.png")
logger.info("Plot saved to tsne_plot.png")
 

# --- Caricamento dati ---
fp = "my_catalog.csv"
df = pd.read_csv(fp)
# Keep only distinct LPs and output specified columns
keep_cols = ['Label', 'LP Title', 'catalog_number', 'Artist']
df_distinct_lp = df.drop_duplicates(subset=['LP Title'])
df_distinct_lp = df_distinct_lp[[col for col in keep_cols if col in df_distinct_lp.columns]]
df_distinct_lp.sort_values(['Label', 'LP Title'], inplace=True)
df_distinct_lp.to_csv('library_lp_distinct.csv', index=False)
logger.info("Libreria con LP distinti e colonne selezionate (Label, LP Title, Catalog#, Artist) salvata in library_lp_distinct.csv (ordinata per Label, LP Title)")
