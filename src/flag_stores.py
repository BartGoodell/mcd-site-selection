"""Clean the SimpleMaps store file and flag special venues by name.
Drops Puerto Rico. Flags in-Walmart, airport-terminal, military-base and
travel-plaza / interstate stores. Name flags are a first pass: they are checked
later against population, jobs and interstate distance.

Usage: python src/flag_stores.py  (run from the site-selection folder)
"""
import pandas as pd

df = pd.read_csv("data/raw/mcdonalds.csv")
df = df[df.state_id != "PR"].copy()
n = df.store_name.str.upper()

df["flag_walmart"] = n.str.contains(r"WAL-?\s?MART|WALMART|\bWM\b|\bWM[#-]", regex=True)
df["flag_airport_name"] = n.str.contains(
    r"(?:AIRPORT|\bDFW\b|\bJFK\b|\bBWI\b|\bMSP\b|SKY HARBOR|HARTSFIELD|CHGO).*(?:TERM|CONC)"
    r"|(?:TERM|CONC).*(?:AIRPORT|GATE \d)|TERM C/GATE|INT'?L ARRIVALS|INT'?L\.? - MAIN TERMINAL"
    r"|SEATAC AIRPORT|SEA-?TAC AIRPORT", regex=True)
df["flag_military_name"] = n.str.contains(
    r"\bAFB\b|AIR FORCE BASE|NAVAL|MARINE CORPS|CAMP (?:LEJEUNE|PENDLETON)|\bAAFES\b"
    r"|(?:FT\.? ?|FORT )(?:BRAGG|HOOD|CAMPBELL|BENNING|BLISS|CARSON|SILL|DRUM|RILEY|POLK|STEWART|LEWIS|KNOX)\b",
    regex=True)
# Highway / travel-center names: used only to validate the interstate feature
df["flag_highway_name"] = n.str.contains(
    r"\bI-?\s?\d{1,3}\b|INTERSTATE|TRAVEL (?:CENTER|PLAZA)|TRAVEL CTR|\bPILOT\b|LOVE'?S|FLYING J"
    r"|TRUCK STOP|SERVICE (?:AREA|PLAZA)|TURNPIKE|TOLLWAY|THRUWAY|\bOASIS\b|REST AREA", regex=True)

df.to_csv("data/interim/stores_flagged.csv", index=False)
print(len(df), df.filter(like="flag_").sum().to_dict())
