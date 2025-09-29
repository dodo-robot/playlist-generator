from playlist_generator.playlists.playlist_builder import build_playlist_from_seed
import pandas as pd
from playlist_generator.utils.camelot_utils import normalize_key_string, key_to_camelot, camelot_to_coords
# Setup logging
import logging, os
import numpy as np

logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)
# --- Caricamento dati ---
fp = "my_catalog.csv"
df = pd.read_csv(fp)
# Example: seed by track title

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


# --- Playlist Generation Parameters ---
bpm_tolerance = 3
min_size = 10
max_size = 20
target_avg_bpm = 127   # Set your desired average BPM here
max_bpm_deviation = 3  # Maximum allowed deviation from target average BPM
camelot_playlists = []
used = set()

playlist, debug_steps = build_playlist_from_seed(
    "In Circles (Original Mix)", df,
    bpm_tolerance=3, min_size=10, max_size=20,
    used=used, target_avg_bpm=127, max_bpm_deviation=3
)
print("Generated playlist indices:", playlist)
for idx in playlist:
    track = f"{df.loc[idx].get('LP Title') +" - "+ df.loc[idx].get('Track Title') +" - "+ df.loc[idx].get('track_artist')}"
    camelot_playlists.append({
        "seed_idx": idx,
        "seed_track": track,
        "seed_camelot": df.loc[idx, 'camelot'],
        "seed_bpm": df.loc[idx, 'BPM'],
        "members_idx": playlist
    })
    logger.info(f"Playlist for seed idx {idx} (code {df.loc[idx, 'camelot']}, bpm {df.loc[idx, 'BPM']}) generated with {len(playlist)} steps.")

final_playlists = []
for pl in camelot_playlists:
    members_set = set(pl['members_idx'])
    if any(len(members_set & set(other['members_idx']))/len(members_set) > 0.7 for other in final_playlists):
        continue
    final_playlists.append(pl)

playlist_dir = 'playlists'
os.makedirs(playlist_dir, exist_ok=True)
for pid, pl in enumerate(final_playlists[:30]):
    out_rows = []
    seen_tracks = set()
    bpms = []
    for i in pl['members_idx']:
        r = df.loc[i]
        member_track = f"{r.get('LP Title') +" - "+ r.get('Track Title') +" - "+ r.get('track_artist')}"
        if member_track in seen_tracks:
            continue
        seen_tracks.add(member_track)
        out_rows.append({
            "playlist_id": pid,
            "seed_idx": pl['seed_idx'],
            "seed_track": pl['seed_track'],
            "member_idx": i,
            "member_track": member_track,
            "member_bpm": r['BPM'],
            "member_camelot": r['camelot'],
            "LP": r.get('LP Title'),
            "genre": r.get('Genre') or r.get('Genre') or r.get('Style')
        })
        if pd.notna(r['BPM']):
            bpms.append(r['BPM'])
    out_df = pd.DataFrame(out_rows)
    # Remove duplicates by member_track (keep first occurrence)
    out_df = out_df.drop_duplicates(subset=['member_track'])
    # Drop specified columns before saving
    cols_to_drop = ['playlist_id', 'seed_idx', 'seed_track', 'member_idx']
    out_df = out_df.drop(columns=[c for c in cols_to_drop if c in out_df.columns])
    avg_bpm = int(round(np.mean(bpms))) if bpms else 'NA'
    playlist_file = os.path.join(playlist_dir, f'playlist_{pid+1}_avgBPM_{avg_bpm}.csv')
    out_df.to_csv(playlist_file, index=False)
    logger.info(f'Saved playlist {pid+1} to {playlist_file} (unique member_track, columns dropped)')
