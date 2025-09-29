
import numpy as np
import pandas as pd
from collections import defaultdict
from playlist_generator.utils.camelot_utils import compatible_codes, energy_num, diag_mix, diag_mix2

def select_seed_indices(df, bpm_max=129):
    valid = []
    for idx, row in df.iterrows():
        code = row['camelot']
        bpm = row['BPM']
        if pd.isna(code) or pd.isna(bpm):
            continue 
        if bpm >= bpm_max:
            continue
        if 120 > bpm:
            continue
        valid.append(idx)
    return valid

def build_camelot_playlist(
    seed_idx, df, bpm_tolerance, min_size, max_size, used,
    target_avg_bpm=None, max_bpm_deviation=5,
    genre_constraint=None, label_constraint=None,
    randomize_candidates=False
):
    playlist = [seed_idx]
    last_idx = seed_idx
    last_code = df.loc[seed_idx, 'camelot']
    last_bpm = df.loc[seed_idx, 'BPM']
    debug_steps = []
    diag_count = 0
    energy_count = 0
    max_diag = 3
    max_energy = 2
    import re
    # Get genre/label of seed for constraint
    seed_genre = df.loc[seed_idx].get('Genre') if genre_constraint else None
    seed_label = df.loc[seed_idx].get('label') if label_constraint else None
    for step in range(max_size-1):
        print(f"[DEBUG] Step {step}: last_idx={last_idx}, last_code={last_code}, last_bpm={last_bpm}")
        compat_codes = compatible_codes(last_code)
        debug_steps.append(f"Step {step}: last_code={last_code}, compat_codes={compat_codes}")
        candidate_set = set()
        m_last = re.match(r"(\d+)([ABab])", str(last_code))
        last_album = df.loc[last_idx].get('LP Title') if 'LP Title' in df.columns else None
        if m_last:
            last_num = int(m_last.group(1))
            last_mode = m_last.group(2).upper()
            last_mode_short = 'm' if last_mode == 'A' else 'd'
            for idx, row in df.iterrows():
                if idx in used or idx in playlist:
                    continue
                # Genre/label constraint
                if genre_constraint and row.get('Genre') != seed_genre:
                    continue
                if label_constraint and row.get('label') != seed_label:
                    continue
                # Album constraint: skip if same album as previous track
                candidate_album = row.get('LP Title') if 'LP Title' in df.columns else None
                if last_album and candidate_album and candidate_album == last_album:
                    continue
                cand_code = row['camelot']
                m_cand = re.match(r"(\d+)([ABab])", str(cand_code))
                if not m_cand:
                    continue
                cand_num = int(m_cand.group(1))
                cand_mode = m_cand.group(2).upper()
                cand_mode_short = 'm' if cand_mode == 'A' else 'd'
                # Energy mix
                if energy_num(last_num, cand_num) and energy_count < max_energy:
                    candidate_set.add((idx, 'energy'))
                # Diagonal mixes
                if (diag_mix(last_num, last_mode_short, cand_num, cand_mode_short) or diag_mix2(last_num, last_mode_short, cand_num, cand_mode_short)) and diag_count < max_diag:
                    candidate_set.add((idx, 'diag'))
                # Standard compatible
                if f"{cand_num}{cand_mode}" in compat_codes:
                    candidate_set.add((idx, 'std'))
        # Remove already used and already in playlist
        candidate_set = set([c for c in candidate_set if c[0] not in used and c[0] not in playlist])
        candidates = list(candidate_set)
        print(f"[DEBUG] Candidates before BPM filter: {len(candidates)}")
        debug_steps.append(f"  Candidates before BPM filter: {len(candidates)}")
        # Only filter if bpm is not NaN and tolerance is not None
        filtered_candidates = []
        for i, typ in candidates:
            bpm_val = df.loc[i, 'BPM']
            if pd.isna(bpm_val):
                continue
            bpm_diff = abs(last_bpm - bpm_val)
            debug_steps.append(f"    Candidate idx {i}: bpm={bpm_val}, last_bpm={last_bpm}, diff={bpm_diff}, tol={bpm_tolerance}, type={typ}")
            if bpm_diff <= bpm_tolerance:
                print(f"[DEBUG] Candidate idx {i} accepted: bpm={bpm_val}, last_bpm={last_bpm}, diff={bpm_diff}, tol={bpm_tolerance}, type={typ}")
                filtered_candidates.append((i, typ))
        candidates = filtered_candidates
        if randomize_candidates and candidates:
            np.random.shuffle(candidates)
        debug_steps.append(f"  Candidates after BPM filter: {len(candidates)}")
        print(f"[DEBUG] Candidates after BPM filter: {len(candidates)}")
        if not candidates:
            debug_steps.append(f"  No candidates left, breaking.")
            print(f"[DEBUG] No candidates left, breaking.")
            break
        # Guide selection by target average BPM if set
        def running_avg_bpm(new_idx):
            bpms = [df.loc[i, 'BPM'] for i in playlist] + [df.loc[new_idx, 'BPM']]
            return np.mean(bpms)

        # Filter candidates by max allowed deviation from target average BPM
        if target_avg_bpm is not None:
            candidates = [(i, typ) for (i, typ) in candidates if abs(running_avg_bpm(i) - target_avg_bpm) <= max_bpm_deviation]
            debug_steps.append(f"  Candidates after avg BPM filter: {len(candidates)}")
            print(f"[DEBUG] Candidates after avg BPM filter: {len(candidates)}")
            if not candidates:
                debug_steps.append(f"  No candidates left after avg BPM filter, breaking.")
                print(f"[DEBUG] No candidates left after avg BPM filter, breaking.")
                break

        # Add more randomness: pick randomly among top N best candidates (N=3 by default)
        N = 3
        import random
        faster_candidates = [(i, typ) for (i, typ) in candidates if df.loc[i, 'BPM'] >= last_bpm]
        def pick_random_top_n(cands, score_fn, n):
            if not cands:
                return None
            sorted_cands = sorted(cands, key=score_fn)
            top_n = sorted_cands[:n] if len(sorted_cands) >= n else sorted_cands
            return random.choice(top_n)

        if faster_candidates:
            if target_avg_bpm is not None:
                picked = pick_random_top_n(faster_candidates, lambda x: abs(running_avg_bpm(x[0]) - target_avg_bpm), N)
            else:
                picked = pick_random_top_n(faster_candidates, lambda x: df.loc[x[0], 'BPM'], N)
        else:
            if target_avg_bpm is not None:
                picked = pick_random_top_n(candidates, lambda x: abs(running_avg_bpm(x[0]) - target_avg_bpm), N)
            else:
                picked = pick_random_top_n(candidates, lambda x: df.loc[x[0], 'BPM'], N)
        if not picked:
            debug_steps.append(f"  No candidates left after random pick, breaking.")
            print(f"[DEBUG] No candidates left after random pick, breaking.")
            break
        next_idx, next_type = picked
        # Update counters
        if next_type == 'diag':
            diag_count += 1
        elif next_type == 'energy':
            energy_count += 1
        playlist.append(next_idx)
        last_idx = next_idx
        last_code = df.loc[next_idx,'camelot']
        last_bpm = df.loc[next_idx,'BPM']
        if len(playlist) >= min_size and np.random.rand() > 0.5:
            debug_steps.append(f"  Playlist reached min_size {min_size}, breaking randomly.")
            break
    return playlist, debug_steps

# New function: build_playlist_from_seed
def build_playlist_from_seed(seed, df, bpm_tolerance=3, min_size=10, max_size=20, used=None,
    target_avg_bpm=None, max_bpm_deviation=5, genre_constraint=None, label_constraint=None, randomize_candidates=True):
    """
    Build a playlist starting from a specified seed track.
    seed: can be an integer index or a unique track identifier (e.g., track title, LP Title, artist)
    df: dataframe of tracks
    used: set of indices already used (optional)
    Other parameters as in build_camelot_playlist
    Returns: playlist (list of indices), debug_steps
    """
    if used is None:
        used = set()
    # If seed is not an integer, try to find index by matching
    if not isinstance(seed, int):
        # Try to match by track title, LP Title, artist
        mask = (
            (df['Track Title'].astype(str).str.lower() == str(seed).lower()) |
            (df['LP Title'].astype(str).str.lower() == str(seed).lower()) |
            (df['track_artist'].astype(str).str.lower() == str(seed).lower())
        )
        matches = df[mask]
        if matches.empty:
            raise ValueError(f"Seed '{seed}' not found in dataframe.")
        seed_idx = matches.index[0]
    else:
        seed_idx = seed
    return build_camelot_playlist(
        seed_idx, df, bpm_tolerance, min_size, max_size, used,
        target_avg_bpm=target_avg_bpm, max_bpm_deviation=max_bpm_deviation,
        genre_constraint=genre_constraint, label_constraint=label_constraint,
        randomize_candidates=randomize_candidates
    )