import pandas as pd
import numpy as np
from sklearn.neighbors import BallTree
import os
import sys
import warnings
import time
import requests
from urllib.parse import urlparse, parse_qs # For parsing the redirect URL

# Suppress warnings
from requests.packages.urllib3.exceptions import InsecureRequestWarning
warnings.simplefilter('ignore', InsecureRequestWarning)
warnings.filterwarnings('ignore')


# --- NEW HELPER FUNCTIONS for GitHub and INEC POST Request ---

# Base URL for the raw GitHub content
GITHUB_BASE_URL = "https://raw.githubusercontent.com/mykeels/inec-polling-units/master/states/"
# URL for the INEC POST request
INEC_LOCATOR_URL = "https://cvr.inecnigeria.org/pu_locator/index"

def fetch_github_json(url_suffix):
    """
    Fetches JSON data from the mykeels/inec-polling-units GitHub repo.
    """
    url = GITHUB_BASE_URL + url_suffix
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.Timeout:
        print(f"Timeout error fetching data from GitHub: {url}")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Error fetching data from GitHub: {url}: {e}")
        return None
    except requests.exceptions.JSONDecodeError:
        print(f"Error decoding JSON response from GitHub: {url}")
        print(f"Response text: {response.text[:200]}...")
        return None

def build_pu_code_to_id_map(target_state_name="FEDERAL CAPITAL TERRITORY"):
    """
    Traverses the GitHub repo to build a map of {pu_code: numeric_pu_id}
    for the target state (FCT).
    """
    print(f"Building PU Code-to-ID map from GitHub for '{target_state_name}'...")
    pu_code_map = {}
    
    # 1. Find State folder
    states_index = fetch_github_json("index.json")
    if not states_index:
        print("Error: Could not fetch states index from GitHub.")
        return None
    
    state_folder = None
    # --- FIX: Iterate over list of objects, not dictionary ---
    for state_info in states_index:
        if isinstance(state_info, dict):
            state_name = state_info.get('name', '')
            folder = state_info.get('folder', '')
            if target_state_name.lower() in state_name.lower():
                state_folder = folder
                print(f"  Found State folder: {state_folder}")
                break
    # --- END FIX ---
    
    if not state_folder:
        print(f"Error: Could not find state '{target_state_name}' in GitHub repo.")
        return None

    # 2. Find LGAs
    lga_index_url = f"{state_folder}/lgas/index.json"
    lgas_index = fetch_github_json(lga_index_url)
    if not lgas_index:
        print(f"Error: Could not fetch LGAs index from {lga_index_url}")
        return None
    print(f"  Found {len(lgas_index)} LGAs. Fetching Wards for each...")

    # 3. Find Wards for each LGA
    # --- FIX: Iterate over list of objects ---
    for lga_info in lgas_index:
        if isinstance(lga_info, dict):
            lga_name = lga_info.get('name', '')
            lga_folder = lga_info.get('folder', '')
            
            if not lga_folder:
                print(f"Warning: No 'folder' key for LGA '{lga_name}'. Skipping.")
                continue

            ward_index_url = f"{state_folder}/lgas/{lga_folder}/wards/index.json"
            wards_index = fetch_github_json(ward_index_url)
            if not wards_index:
                print(f"Warning: Could not fetch Wards for LGA '{lga_name}'. Skipping.")
                continue
            
            # 4. Find PUs for each Ward
            # --- FIX: Iterate over list of objects ---
            for ward_info in wards_index:
                if isinstance(ward_info, dict):
                    ward_name = ward_info.get('name', '')
                    ward_folder = ward_info.get('folder', '')

                    if not ward_folder:
                        print(f"Warning: No 'folder' key for Ward '{ward_name}'. Skipping.")
                        continue
                        
                    units_url = f"{state_folder}/lgas/{lga_folder}/wards/{ward_folder}/units/index.json"
                    units_data = fetch_github_json(units_url)
                    if not units_data:
                        print(f"Warning: Could not fetch Units for Ward '{ward_name}'. Skipping.")
                        continue
                        
                    # 5. Populate the map
                    for unit in units_data:
                        if isinstance(unit, dict) and 'code' in unit and 'id' in unit:
                            pu_code_map[unit['code']] = unit['id']
            # --- END FIX ---
    # --- END FIX ---

    print(f"Successfully built map for {len(pu_code_map)} Polling Units from GitHub.")
    return pu_code_map

def fetch_pu_coordinates(numeric_pu_id):
    """
    Fetches coordinates for a single numeric PU ID by making a POST request
    to the /pu_locator/index and parsing the 302 redirect.
    """
    if pd.isna(numeric_pu_id):
        return (np.nan, np.nan)
        
    try:
        # The form data payload
        payload = {
            'data[Search][polling_unit_id]': int(numeric_pu_id)
        }
        
        # Make the POST request, *disabling* automatic redirects
        response = requests.post(INEC_LOCATOR_URL, data=payload, allow_redirects=False, timeout=30, verify=False)

        # Check for the 302 Found redirect status
        if response.status_code == 302:
            location_url = response.headers.get('location')
            if location_url and 'maps.google.com' in location_url:
                # Parse the Google Maps URL
                parsed_url = urlparse(location_url)
                query_params = parse_qs(parsed_url.query)
                
                if 'q' in query_params:
                    # The 'q' param is 'latitude,longitude'
                    coords = query_params['q'][0].split(',')
                    if len(coords) == 2:
                        lat = float(coords[0])
                        lon = float(coords[1])
                        return (lat, lon)
        
        # If not 302, or no location, or parse failed
        print(f"Warning: Could not get redirect URL for PU ID {numeric_pu_id}. Status: {response.status_code}")
        return (np.nan, np.nan)

    except requests.exceptions.Timeout:
        print(f"Timeout error fetching coordinates for PU ID {numeric_pu_id}")
        return (np.nan, np.nan)
    except Exception as e:
        print(f"Error fetching coordinates for PU ID {numeric_pu_id}: {e}")
        return (np.nan, np.nan)

# --- END HELPER FUNCTIONS ---


# --- 1. DATASET PREPARATION ---

# File path
file_path = 'FCT_crosschecked.csv'

# Check if file exists, if not, download it
if not os.path.exists(file_path):
    print(f"File not found. Attempting to download '{file_path}'...")
    try:
        import gdown
        file_id = '1ttqml08s3FmvAO5ckty48a0DIXRLjkRA'
        gdown.download(id=file_id, output=file_path, quiet=False)
        print("File downloaded successfully.")
    except ImportError:
        print("gdown module not found. Please install it: pip install gdown")
        sys.exit()
    except Exception as e:
        print(f"Error downloading file: {e}")
        print("Please manually download 'FCT_crosschecked.csv' and place it in the same directory.")
        sys.exit()

# Load dataset
try:
    df = pd.read_csv(file_path)
    print("Dataset loaded successfully.")
except FileNotFoundError:
    print(f"Failed to load '{file_path}'. Please ensure it is in the correct directory.")
    sys.exit()

# Define key columns
party_cols = ['APC', 'LP', 'NNPP', 'PDP']
coord_cols = ['latitude', 'longitude']
pu_name_col = 'PU-Name'
pu_code_col = 'PU-Code' # This is the key (e.g., '37-06-10-001')
ward_col = 'Ward'
lga_col = 'LGA'
state_col = 'State'

# Verify necessary columns exist
required_cols = party_cols + [pu_name_col, pu_code_col, ward_col, lga_col, state_col]
missing_cols = [col for col in required_cols if col not in df.columns]

if missing_cols:
    print(f"Error: The dataset is missing the following required columns: {missing_cols}")
    sys.exit()

# Ensure latitude/longitude columns exist, even if empty
if 'latitude' not in df.columns:
    df['latitude'] = np.nan
    print("Created missing 'latitude' column.")
if 'longitude' not in df.columns:
    df['longitude'] = np.nan
    print("Created missing 'longitude' column.")

# Convert existing coordinates to numeric (in case some are pre-filled)
df['latitude'] = pd.to_numeric(df['latitude'], errors='coerce')
df['longitude'] = pd.to_numeric(df['longitude'], errors='coerce')


# --- New Coordinate Fetching Block (GitHub + INEC POST) ---
print("\n--- Fetching Official Coordinates using GitHub + INEC Redirect Method ---")

# 1. Build the map of {PU-Code: numeric_id} from GitHub
pu_code_to_id_map = build_pu_code_to_id_map(target_state_name="FEDERAL CAPITAL TERRITORY")

if not pu_code_to_id_map:
    print("Error: Failed to build PU Code-to-ID map. Cannot fetch coordinates.")
    sys.exit()

# 2. Map the numeric IDs to the DataFrame
df['numeric_pu_id'] = df[pu_code_col].map(pu_code_to_id_map)

missing_ids_count = df['numeric_pu_id'].isna().sum()
if missing_ids_count > 0:
    print(f"Warning: {missing_ids_count} rows in the CSV had PU-Codes not found in the GitHub repo.")
    # Check if there's at least one row with a missing ID before trying to access iloc[0]
    if missing_ids_count < len(df):
        try:
            missing_example = df[df['numeric_pu_id'].isna()][pu_code_col].iloc[0]
            print(f"  Example missing PU-Code: {missing_example}")
        except IndexError:
             print("  Could not retrieve example missing PU-Code.")
    else:
        print("  All rows are missing PU-Code mappings.")


# 3. Fetch coordinates for each *unique* numeric ID
# This avoids making thousands of duplicate POST requests
unique_numeric_ids = df['numeric_pu_id'].dropna().unique()
print(f"Found {len(unique_numeric_ids)} unique PU IDs to fetch coordinates for (this will take time)...")

coord_map = {}
fetch_count = 0
for num_id in unique_numeric_ids:
    # Add a small delay to be polite to the INEC server
    time.sleep(0.5) 
    coord_map[num_id] = fetch_pu_coordinates(num_id)
    fetch_count += 1
    if fetch_count % 50 == 0:
        print(f"  ... fetched coordinates for {fetch_count} / {len(unique_numeric_ids)} unique PUs ...")

print("Coordinate fetching complete.")

# 4. Apply fetched coordinates to the DataFrame
print("Applying fetched coordinates to the dataset...")

def get_lat(num_id):
    return coord_map.get(num_id, (np.nan, np.nan))[0]

def get_lon(num_id):
    return coord_map.get(num_id, (np.nan, np.nan))[1]

# Apply the new coordinates, overwriting any old/invalid ones
df['latitude'] = df['numeric_pu_id'].apply(get_lat)
df['longitude'] = df['numeric_pu_id'].apply(get_lon)

applied_count = df['latitude'].notna().sum()
rows_still_missing = df['latitude'].isna().sum()

print(f"Successfully applied coordinates for {applied_count} rows.")
if rows_still_missing > 0:
    print(f"Warning: {rows_still_missing} rows still have missing/invalid coordinates (could not be found or parsed).")
    if rows_still_missing < len(df):
        try:
            missing_pu_codes = df[df['latitude'].isna()][pu_code_col].tolist()
            print(f"  Example missing PU Codes: {missing_pu_codes[:10]}...")
        except IndexError:
             print("  Could not retrieve example missing PU-Codes.")
    else:
         print("  All rows failed coordinate lookup.")

# --- End of New Coordinate Fetching Block ---


# Clean party vote columns
for col in party_cols:
    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)

print("Data cleaning and coordinate fetching complete.")

