import time
import requests
import pandas as pd

ACCESS_TOKEN="dIDuCZ0rl50UOUmHAJYYIfgGx3kXEc"

class BeatportAPI:
    BASE_URL = "https://api.beatport.com/v4"
    
    def __init__(self, access_token=None):
        
        self.headers = {
            "Accept": "application/json"
        }
        if access_token:
            self.headers["Authorization"] = f"Bearer {access_token}"

    def search_releases(self, artist_name=None, catalog_number=None, label_name=None, release_name=None, page=1, per_page=150):
        """Search releases by title, artist, or catalog number"""
        url = f"{self.BASE_URL}/catalog/releases"
        # Construct the query parameters
        params = {
            "perPage": per_page,
            "type": "Album"
        }
        if artist_name:
            params["artist_name"] = artist_name
        if catalog_number:
            params["catalog_number"] = catalog_number
        if label_name:
            params["label_name"] = label_name
        if release_name:
            params["name"] = release_name   

        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()
        return response.json()

    def get_release_by_id(self, release_id):
        """Fetch detailed release info by ID"""
        url = f"{self.BASE_URL}/catalog/releases/{release_id}"
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            print(f"[ERROR] HTTPError for release_id {release_id}: {e}")
            return None
    
    def get_release(self, url):
        """Fetch detailed release info by URL"""
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            print(f"[ERROR] HTTPError for track url {url}: {e}")
            return None


# Example usage:
if __name__ == "__main__":
    beatport = BeatportAPI(ACCESS_TOKEN)

    import csv
    input_csv = "_not_found_beatport.csv"
    output_csv = "track_release_data.csv"
    not_found_csv = "not_found_beatport.csv"

    with open(input_csv, newline='', encoding='utf-8') as infile, \
         open(output_csv, mode="w", newline='', encoding="utf-8") as outfile, \
         open(not_found_csv, mode="w", newline='', encoding="utf-8") as notfoundfile:
        reader = csv.DictReader(infile)
        writer = csv.writer(outfile)
        notfound_writer = csv.writer(notfoundfile)
        writer.writerow(["Artist","LP Title","Label","Release Year","Genre","Track Title","BPM","Key","track_artist","catalog_number"])
        notfound_writer.writerow(["Artist","Title","Label","Catalog#","Reason"])

        for idx, row in enumerate(reader, 1):
            time.sleep(1)  # To respect API rate limits
            artist = row.get('Artist', '').strip()
            title = row.get('Title', '').strip()
            catalog_number = row.get('Catalog#', '').strip()
            label_name = row.get('Label', '').strip()

            print(f"[DEBUG] Processing row {idx}: Artist='{artist}', Title='{title}', Catalog#='{catalog_number}', Label='{label_name}'")

            found_match = False
            release_details = None
            results = None

            # Try label and catalog_number first
            if label_name and catalog_number:
                print(f"[DEBUG] Searching by label and catalog_number...")
                time.sleep(.2)
                results = beatport.search_releases(label_name=label_name, catalog_number=catalog_number)
                for release in results.get("results", []):
                    print(f"[DEBUG] Checking release: {release.get('name', '')} (ID: {release.get('id', '')})")
                    time.sleep(.2)
                    release_details = beatport.get_release_by_id(release["id"])
                    if not release_details:
                        continue
                    if (release_details['label']['name'].lower() == label_name.lower() and
                        release_details['catalog_number'].lower() == str(catalog_number).lower()):
                        found_match = True
                        print(f"[DEBUG] Match found by label/catalog: {release_details['name']}")
                        break
                # Fallback to artist/title
                if not found_match and artist and title:
                    print(f"[DEBUG] Fallback: searching by artist and title...")
                    time.sleep(.2)
                    results = beatport.search_releases(artist_name=artist, release_name=title)
                    for release in results.get("results", []):
                        print(f"[DEBUG] Checking release: {release.get('name', '')} (ID: {release.get('id', '')})")
                        time.sleep(.2)
                        release_details = beatport.get_release_by_id(release["id"])
                        if not release_details:
                            continue
                        artist_names = [a['name'].lower() for a in release['artists']]
                        if (artist.lower() in artist_names and title.lower() in release['name'].lower()):
                            found_match = True
                            print(f"[DEBUG] Match found by artist/title: {release_details['name']}")
                            break
                    if not found_match and label_name and title:
                        print(f"[DEBUG] Fallback: searching by label and title...")
                        time.sleep(.2)
                        results = beatport.search_releases(label_name=label_name, release_name=title)
                        for release in results.get("results", []):
                            print(f"[DEBUG] Checking release: {release.get('name', '')} (ID: {release.get('id', '')})")
                            time.sleep(.2)
                            release_details = beatport.get_release_by_id(release["id"])
                            if not release_details:
                                continue
                            if (release_details['label']['name'].lower() == label_name.lower() and
                                release_details['name'].lower() == title.lower()):
                                found_match = True
                                print(f"[DEBUG] Match found by label/title: {release_details['name']}")
                                break
            elif artist and title:
                print(f"[DEBUG] Searching by artist and title...")
                time.sleep(.2)
                results = beatport.search_releases(artist_name=artist, release_name=title)
                for release in results.get("results", []):
                    print(f"[DEBUG] Checking release: {release.get('name', '')} (ID: {release.get('id', '')})")
                    time.sleep(.2)
                    release_details = beatport.get_release_by_id(release["id"])
                    if not release_details:
                        continue
                    artist_names = [a['name'].lower() for a in release['artists']]
                    if (artist.lower() in artist_names and title.lower() in release['name'].lower()):
                        found_match = True
                        print(f"[DEBUG] Match found by artist/title: {release_details['name']}")
                        break
                if not found_match and label_name and title:
                    print(f"[DEBUG] Fallback: searching by label and title...")
                    time.sleep(.2)
                    results = beatport.search_releases(label_name=label_name, release_name=title)
                    for release in results.get("results", []):
                        print(f"[DEBUG] Checking release: {release.get('name', '')} (ID: {release.get('id', '')})")
                        time.sleep(.2)
                        release_details = beatport.get_release_by_id(release["id"])
                        if not release_details:
                            continue
                        if (release_details['label']['name'].lower() == label_name.lower() and
                            release_details['name'].lower() == title.lower()):
                            found_match = True
                            print(f"[DEBUG] Match found by label/title: {release_details['name']}")
                            break
            else:
                print(f"[DEBUG] Skipping row {idx}: insufficient info to search.")
                notfound_writer.writerow([artist, title, label_name, catalog_number, "Insufficient info to search"]) 
                continue

            if found_match and release_details and release_details.get('tracks'):
                print(f"[DEBUG] Writing tracks for release: {release_details.get('name', '')}")
                for track in release_details.get('tracks', []):
                    time.sleep(.2)
                    track_release = beatport.get_release(track)
                    if not track_release:
                        print(f"[DEBUG] Skipping track (failed to fetch details)")
                        continue
                    artist_names = ', '.join([a['name'] for a in track_release.get('artists', [])])
                    lp_title = track_release.get('release', {}).get('name', '')
                    label = track_release.get("release", {}).get('label', {}).get('name', '')
                    release_year = track_release.get('publish_date', '')[:4] if track_release.get('publish_date') else ''
                    genre = track_release.get('genre', {}).get('name', '') if track_release.get('genre') else ''
                    catalog_number_out = track_release.get('catalog_number', '')
                    track_title = track_release.get('name', '')
                    mix_name = track_release.get('mix_name', '')
                    if mix_name and mix_name.lower() not in track_title.lower():
                        track_title = f"{track_title} ({mix_name})"
                    track_artist = ', '.join([a['name'] for a in track_release.get('artists', [])])
                    bpm = track_release.get('bpm', '')
                    key = track_release.get('key', {}).get("name", "")
                    print(f"[DEBUG] Track: {track_title} | BPM: {bpm} | Key: {key}")
                    writer.writerow([artist_names, lp_title, label, release_year, genre, track_title, bpm, key, track_artist, catalog_number_out])
            else:
                print(f"[DEBUG] No matching release or no tracks found for row {idx}.")
                notfound_writer.writerow([artist, title, label_name, catalog_number, "No match or no tracks found"]) 
    print(f"Track release data written to {output_csv}")
    print(f"Unmatched releases written to {not_found_csv}")
