import base64
import configparser
import csv
import io
import os
import streamlit as st

# --- Stat Limits & Constraints ---
STAT_LIMITS = {
    "STRENGTH": 150.0,
    "FINESSE": 150.0,
    "VITALITY": 150.0,
    "INTELLIGENCE": 150.0,
    "ENDURANCE": 30.0,
    "HASTE": 30.0,
}

STAT_ORDER = ["STRENGTH", "FINESSE", "VITALITY", "INTELLIGENCE", "ENDURANCE", "HASTE"]

# --- Helper Function: Load Internal Item ID Map ---
@st.cache_data
def load_item_map():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "Copy of Death's Gambit Item IDS - Sheet1 (1).csv")
    
    item_map = {}
    if os.path.exists(csv_path):
        with open(csv_path, mode="r", encoding="utf-8") as f:
            reader = csv.reader(f)
            for row in reader:
                if len(row) >= 1:
                    try:
                        # Clean and isolate the ID key
                        item_id = str(int(row[0].strip()))  
                        
                        # Grab the name if column 2 exists, otherwise leave it empty
                        item_name = row[1].strip() if len(row) >= 2 else ""
                        
                        # Fix: If the name is empty, just spaces, or literally "???", flag it as Unknown Item
                        if not item_name or item_name == "???":
                            item_name = "Unknown Item"
                            
                        item_map[item_id] = item_name
                    except ValueError:
                        # Skip headers or malformed formatting rows gracefully
                        continue
    else:
        st.error(f"⚠️ Dev Warning: Core database file missing at target path: '{csv_path}'")
        
    return item_map

# Run database build once on app launch (cached thereafter)
ITEM_MAP = load_item_map()

# --- Web Page Layout Settings ---
st.set_page_config(page_title="Death's Gambit Editor", page_icon="⚔️", layout="centered")

st.title("⚔️ Death's Gambit Save Editor")
st.caption("A streamlined, web-based tool to safely modify your player stats and view inventory.")
st.write("---")

# Navigation Menu
mode = st.radio(
    "Choose Editor Mode:",
    ["👤 Edit Player", "🎒 Inventory"],
    horizontal=True
)
st.write("---")

# ================= SHARED DIRECTIONS NOTE =================
def show_getting_started_note(file_target_desc):
    st.info(f"💡 **Getting Started:** Drop your game's `{file_target_desc}` file here to automatically pull up your profile data.")
    st.markdown(
        """
        ---
        **📌 Save File Location & Guide**
        * **On Windows:** Your *Death's Gambit: Afterlife* save files are located in your local AppData folder. You can access it by pressing **Windows Key + R**, typing `%LocalAppData%\\deathsgambit397` into the Run prompt, and hitting **Enter**. 
        * **Saves Slots:** Your saves are grouped by in-game slot. Slot 1 corresponds to `deaths_gambit0`, Slot 2 is `deaths_gambit1`, and so on.
        * **How to Edit Stats:** Click the "👤 Edit Player" mode, upload `player.sav`, adjust your stats as you see fit, and click the apply button to export.
        * **Inventory Limitations (WIP):** Inventory editing is currently a work in progress. As of now, you can only view your items, and please note that not all items have been indexed in our database yet.
        """
    )

# ================= PLAYER EDITOR MODE =================
if mode == "👤 Edit Player":
    uploaded_file = st.file_uploader("Drag and drop or browse your 'player.sav' file", type=["sav"])

    if uploaded_file is not None:
        try:
            encoded_data = uploaded_file.read()
            decoded_bytes = base64.b64decode(encoded_data)
            decoded_text = decoded_bytes.decode("utf-8", errors="ignore")
            
            config = configparser.ConfigParser(strict=False, interpolation=None)
            config.optionxform = str  
            config.read_string(decoded_text)
            
            if not config.has_section("STATS"):
                st.error("❌ Error: The [STATS] block layout could not be located inside this save file.")
            else:
                st.subheader("📊 Character Attribute Table")
                st.write("Adjust your stats below. The system automatically restricts maximum values based on game limitations.")
                
                col_name, col_current, col_modify = st.columns([2, 1, 2])
                col_name.markdown("**Attribute**")
                col_current.markdown("**Current**")
                col_modify.markdown("**Adjust Level**")
                st.write("---")
                
                user_modifications = {}
                
                for stat in STAT_ORDER:
                    display_title = stat.capitalize()
                    raw_val = config.get("STATS", stat, fallback="0.000000")
                    try:
                        current_stat_level = int(float(raw_val.strip('"')))
                    except ValueError:
                        current_stat_level = 0
                    
                    c1, c2, c3 = st.columns([2, 1, 2])
                    c1.write(f"**{display_title}**")
                    c2.write(f"` {current_stat_level} `")
                    
                    max_allowed_cap = int(STAT_LIMITS[stat])
                    adjusted_value = c3.number_input(
                        label=f"Edit {display_title}",
                        min_value=0,
                        max_value=max_allowed_cap,
                        value=current_stat_level,
                        step=1,
                        label_visibility="collapsed",
                        key=f"input_{stat}"
                    )
                    
                    user_modifications[stat] = adjusted_value
                    
                st.write("---")
                
                if st.button("🔥 Apply Changes & Generate Save", use_container_width=True, type="primary"):
                    for stat, final_val in user_modifications.items():
                        config.set("STATS", stat, f'"{float(final_val):.6f}"')
                        
                    string_buffer = io.StringIO()
                    config.write(string_buffer, space_around_delimiters=False)
                    raw_lines = string_buffer.getvalue().splitlines()
                    
                    sanitized_lines = [line for line in raw_lines if line.strip() and ("=" in line or line.strip().startswith("["))]
                    final_formatted_text = "\n".join(sanitized_lines) + "\n"
                    
                    processed_bytes = final_formatted_text.encode("utf-8")
                    final_save_payload = base64.b64encode(processed_bytes)
                    
                    st.success("✅ Changes calculated successfully! Ready to export.")
                    st.download_button(
                        label="💾 Download Patched player.sav",
                        data=final_save_payload,
                        file_name="player.sav",
                        mime="application/octet-stream",
                        use_container_width=True
                    )
                
        except Exception as error_message:
            st.error(f"⚠️ App processing crash occurred: {error_message}")
    else:
        show_getting_started_note("player.sav")

# ================= INVENTORY MODE =================
elif mode == "🎒 Inventory":
    st.subheader("🎒 Inventory Viewer")
    st.write("Upload your `inventory.sav` file below to see a breakdown of your items.")
    
    uploaded_inv_file = st.file_uploader("Drag and drop or browse your 'inventory.sav' file", type=["sav"], key="inv_uploader")

    if uploaded_inv_file is not None:
        try:
            encoded_data = uploaded_inv_file.read()
            decoded_bytes = base64.b64decode(encoded_data)
            decoded_text = decoded_bytes.decode("utf-8", errors="ignore")
            
            config = configparser.ConfigParser(strict=False, interpolation=None)
            config.optionxform = str
            config.read_string(decoded_text)
            
            if not config.has_section("inventory"):
                st.error("❌ Error: The [inventory] block could not be located inside this save file.")
            else:
                inventory_data = []
                
                for slot_num in range(1, 169):
                    slot_key = f"slot{slot_num}"
                    raw_slot_val = config.get("inventory", slot_key, fallback='"0:0:"')
                    clean_val = raw_slot_val.strip('"')
                    
                    parts = clean_val.split(":")
                    if len(parts) >= 2:
                        item_id = parts[0]
                        quantity = parts[1]
                        
                        # Reference internal map parsed from your database file
                        item_name = ITEM_MAP.get(item_id, "Unknown Item")
                        
                        # Filter out empty item slots (0 and 1 are empty/NIL slots)
                        if item_id not in ["0", "1"]:
                            inventory_data.append({
                                "Slot Number": f"Slot {slot_num}",
                                "Item ID": item_id,
                                "Item Name": item_name,
                                "Item Quantity": quantity
                            })
                
                if inventory_data:
                    st.success(f"📊 Successfully read inventory data! Found {len(inventory_data)} items.")
                    st.dataframe(inventory_data, use_container_width=True, hide_index=True)
                else:
                    st.info("ℹ️ Your inventory appears to be completely empty!")
                    
        except Exception as error_message:
            st.error(f"⚠️ App processing crash occurred while reading inventory: {error_message}")
    else:
        show_getting_started_note("inventory.sav")