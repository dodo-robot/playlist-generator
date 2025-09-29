
import os
import numpy as np
import time
import pandas as pd
import matplotlib.pyplot as plt
from collections import defaultdict
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

# Import modularized logic
from playlist_generator.utils.camelot_utils import normalize_key_string, key_to_camelot, camelot_to_coords
from playlist_generator.playlists.playlist_builder import select_seed_indices, build_camelot_playlist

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


# --- Playlist Generation Parameters ---
bpm_tolerance = 3
min_size = 10
max_size = 20
target_avg_bpm = 127   # Set your desired average BPM here
max_bpm_deviation = 3  # Maximum allowed deviation from target average BPM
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

# Only allow seeds from the most common Camelot codes
# top_n = 10
# common_codes = set([code for code, _ in camelot_counts.most_common(top_n)])
# logger.info(f"\nAllowed seed Camelot codes: {sorted(common_codes)}\n")

# Use modularized seed selection
import random
seed_indices = select_seed_indices(df, bpm_max=140)
random.shuffle(seed_indices)
logger.debug(f"Number of valid seed tracks: {len(seed_indices)}")
logger.info(f"Number of valid seed tracks (BPM 120-140, with Camelot key): {len(seed_indices)}")

final_playlists = []
for idx in seed_indices:
    if idx in used:
        continue
    logger.debug(f"Trying seed idx {idx} (code {df.loc[idx, 'camelot']}, bpm {df.loc[idx, 'BPM']})")
    playlist, debug_steps = build_camelot_playlist(
        idx, df, bpm_tolerance, min_size, max_size, used,
        target_avg_bpm=target_avg_bpm, max_bpm_deviation=max_bpm_deviation, 
        genre_constraint=False, label_constraint=False,
        randomize_candidates=True
    )
    if len(playlist) >= min_size:
        for i in playlist:
            used.add(i)
        track = f"{df.loc[idx].get('LP Title') +" - "+ df.loc[idx].get('Track Title') +" - "+ df.loc[idx].get('track_artist')}"
        camelot_playlists.append({
            "seed_idx": idx,
            "seed_track": track,
            "seed_camelot": df.loc[idx, 'camelot'],
            "seed_bpm": df.loc[idx, 'BPM'],
            "members_idx": playlist
        })
        logger.debug(f"Playlist for seed idx {idx} (code {df.loc[idx, 'camelot']}, bpm {df.loc[idx, 'BPM']}) generated with {len(playlist)} steps.")
    else:
        logger.debug(f"Playlist for seed idx {idx} (code {df.loc[idx, 'camelot']}, bpm {df.loc[idx, 'BPM']}) too short: {len(playlist)} steps.")
        for d in debug_steps:
            logger.debug(d)

# Remove duplicates from camelot_playlists
logger.info(f"Generated {len(camelot_playlists)} camelot-based playlists before deduplication.")
# Riduciamo playlist ridondanti (se hanno alta overlap >70%)
for pl in camelot_playlists:
    members_set = set(pl['members_idx'])
    if any(len(members_set & set(other['members_idx']))/len(members_set) > 0.7 for other in final_playlists):
        continue
    final_playlists.append(pl)

# Save each playlist to a separate file in a folder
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

 
logger.info(f"Playlist armoniche generate (prime 30 salvate): {len(final_playlists)} -> saved to folder '{playlist_dir}'")

# Mostra alcune playlist di esempio
logger.info("\nEsempio di 5 playlist armoniche generate (show up to 8 tracce ciascuna):\n")
for pid, pl in enumerate(final_playlists[:5]):
    logger.info(f"Playlist {pid} — seed idx {pl['seed_idx']}, seed track: {pl['seed_track']}, seed camelot {pl['seed_camelot']}, bpm {pl['seed_bpm']}")
    a_count = 0
    b_count = 0
    for i in pl['members_idx'][:8]:
        r = df.loc[i]
        title = r.get('track_title') or r.get('track_artist') or r.get('Artist')
        camelot = r['camelot']
        if pd.notna(camelot):
            if str(camelot).endswith('A'):
                a_count += 1
            elif str(camelot).endswith('B'):
                b_count += 1
    logger.info(f"  - {int(i)} | {title} — {r['BPM']} bpm — {camelot} — genre: {r.get('Genre') or r.get('Genre')}")
    logger.info(f"  [A (minor): {a_count}, B (major): {b_count} in this sample]")
    logger.info("----\n")
# Print overall distribution of A/B codes in all playlist members
all_camelots = []
for pl in final_playlists:
    for i in pl['members_idx']:
        camelot = df.loc[i]['camelot']
        if pd.notna(camelot):
            all_camelots.append(str(camelot))
import collections
ab_counts = collections.Counter([c[-1] for c in all_camelots if c[-1] in ['A','B']])
logger.info(f"\nOverall playlist member Camelot code distribution: {dict(ab_counts)} (A=minor, B=major)")
 
