import pandas as pd
import numpy as np
import re
from collections import defaultdict

# --- Camelot Key Utilities ---
camelot_map = {
    "1A": "Ab minor",   "1B": "B major",
    "2A": "Eb minor",   "2B": "F# major",
    "3A": "Bb minor",   "3B": "C# major",
    "4A": "F minor",    "4B": "Ab major",
    "5A": "C minor",    "5B": "Eb major",
    "6A": "G minor",    "6B": "Bb major",
    "7A": "D minor",    "7B": "F major",
    "8A": "A minor",    "8B": "C major",
    "9A": "E minor",    "9B": "G major",
    "10A": "B minor",   "10B": "D major",
    "11A": "F# minor",  "11B": "A major",
    "12A": "C# minor",  "12B": "E major"
}

inv_camelot = {}
for code, name in camelot_map.items():
    inv_camelot[name.lower()] = code
# Add enharmonic and alternate spellings
inv_camelot.update({
    "g# minor": "1A", "ab minor": "1A",
    "d# minor": "2A", "eb minor": "2A",
    "a# minor": "3A", "bb minor": "3A",
    "c# minor": "12A", "db minor": "12A",
    "f# minor": "11A", "gb minor": "11A",
    "c# major": "3B", "db major": "3B",
    "gb major": "2B", "f# major": "2B",
    "ab major": "4B", "g# major": "4B",
    "a# major": "3B", "bb major": "3B"  # <-- Add A# Major and Bb Major to 3B
})

def normalize_key_string(s):
    if pd.isna(s):
        return ""
    s = s.strip()
    s = s.replace("major", "major").replace("minor", "minor")
    s = s.replace("maj", "major").replace("min", "minor")
    s = s.replace("♯", "#").replace("♭", "b")
    s = re.sub(r'\s*\(.*\)\s*', '', s)
    s = s.replace(".", "")
    s = s.strip()
    parts = s.split()
    if len(parts) == 1:
        m = re.match(r'^([A-Ga-g][#b]?)(m|M|maj|min|major|minor)?$', parts[0])
        if m:
            root = m.group(1).upper().replace('B', 'b') if 'b' in m.group(1) else m.group(1).upper()
            mod = m.group(2)
            if mod is None:
                mod = 'major'
            else:
                mod = 'minor' if mod.lower().startswith('m') else 'major'
            return f"{root} {mod}"
        return parts[0].lower()
    root = parts[0].upper()
    mode = 'major' if 'maj' in parts[1].lower() or parts[1].lower().startswith('m')==False and 'min' not in parts[1].lower() else 'minor'
    return f"{root} {mode}"

def key_to_camelot(key_str):
    s = normalize_key_string(key_str).lower()
    if s in inv_camelot:
        return inv_camelot[s]
    s2 = s.replace('#', 'sharp').replace('b', 'b')
    for nm, code in inv_camelot.items():
        if nm in s or s in nm:
            return code
    return np.nan

def camelot_to_coords(code):
    if pd.isna(code):
        return (np.nan, np.nan, np.nan, np.nan)
    m = re.match(r'(\d+)([ABab])', str(code))
    if not m:
        return (np.nan, np.nan, np.nan, np.nan)
    number = int(m.group(1))
    mode = m.group(2).upper()
    angle_deg = (number - 1) * 30.0 + (15.0 if mode == 'B' else 0.0)
    angle_rad = np.deg2rad(angle_deg)
    x = np.cos(angle_rad)
    y = np.sin(angle_rad)
    return (number, mode, x, y)

def compatible_codes(code):
    if pd.isna(code):
        return []
    m = re.match(r'(\d+)([AB])', str(code), flags=re.IGNORECASE)
    if not m:
        return []
    n = int(m.group(1))
    mod = m.group(2).upper()
    candidates = [f"{n}{mod}"]
    opp = 'B' if mod == 'A' else 'A'
    candidates.append(f"{n}{opp}")
    n_minus = 12 if n == 1 else n-1
    n_plus = 1 if n == 12 else n+1
    candidates.append(f"{n_minus}{mod}")
    candidates.append(f"{n_plus}{mod}")
    return list(dict.fromkeys(candidates))


def energy_num(num1, num2):
    # 4A -> 6A or 4A -> 11A
    # num1, num2 are integers 1-12
    if num1 == num2 - 2 or num1 == num2 + 10:
        return True
    elif num1 == num2 - 7 or num1 == num2 + 5:
        return True
    else:
        return False

def diag_mix(num1, key1, num2, key2):
    # 4A -> 3B or 4B -> 5A
    # key1/key2: 'm' for minor (A), 'd' for major (B)
    if num1 == num2 - 1 or num1 == num2 + 11:
        if key1 == 'd' and key2 == 'm':
            return True
        else:
            return False
    elif num1 == num2 + 1 or num1 == num2 - 11:
        if key1 == 'm' and key2 == 'd':
            return True
        else:
            return False
    else:
        return False

def diag_mix2(num1, key1, num2, key2):
    # 4A -> 7B or 4B -> 1A
    # key1/key2: 'm' for minor (A), 'd' for major (B)
    if num1 == num2 - 3 or num1 == num2 + 9:
        if key1 == 'm' and key2 == 'd':
            return True
        else:
            return False
    elif num1 == num2 + 3 or num1 == num2 - 9:
        if key1 == 'd' and key2 == 'm':
            return True
        else:
            return False
    else:
        return False