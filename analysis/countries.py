"""Country name -> ISO3 code and WHR region.

WHR uses its own country spellings, which change between editions ("Turkiye",
"Türkiye", "Congo (Kinshasa)", "DR Congo", ...). Known spellings are mapped explicitly;
everything else goes through pycountry. Unmapped names raise an error listing all of them.
"""

from __future__ import annotations

import pycountry

# Spellings that refer to the same country across editions -> one canonical name.
CANONICAL_NAMES: dict[str, str] = {
    "Swaziland": "Eswatini",
    "Turkiye": "Türkiye",
    "Turkey": "Türkiye",
    "Czech Republic": "Czechia",
    "Congo (Kinshasa)": "DR Congo",
    "Congo (Brazzaville)": "Congo",
    "Hong Kong S.A.R. of China": "Hong Kong SAR of China",
    "Somaliland region": "Somaliland Region",
    "Ivory Coast": "Côte d'Ivoire",
    "Côte d’Ivoire": "Côte d'Ivoire",
    "Laos": "Lao PDR",
    "South Korea": "Republic of Korea",
    "Moldova": "Republic of Moldova",
    "Russia": "Russian Federation",
    "Vietnam": "Viet Nam",
    "Macedonia": "North Macedonia",
    "Palestinian Territories": "State of Palestine",
}

# WHR-specific names that pycountry cannot resolve (or resolves ambiguously).
# Non-ISO territories get user-assigned codes (X..); they are kept in the analysis
# but cannot be drawn on the choropleth.
ISO3_OVERRIDES: dict[str, str] = {
    "Türkiye": "TUR",
    "Taiwan Province of China": "TWN",
    "Hong Kong SAR of China": "HKG",
    "State of Palestine": "PSE",
    "Congo": "COG",
    "DR Congo": "COD",
    "Côte d'Ivoire": "CIV",
    "Lao PDR": "LAO",
    "Republic of Korea": "KOR",
    "Republic of Moldova": "MDA",
    "Russian Federation": "RUS",
    "Viet Nam": "VNM",
    "Iran": "IRN",
    "Syria": "SYR",
    "Bolivia": "BOL",
    "Venezuela": "VEN",
    "Tanzania": "TZA",
    "Kosovo": "XKX",
    "North Cyprus": "XNC",
    "Somaliland Region": "XSL",
    "Eswatini": "SWZ",
    "Czechia": "CZE",
    "North Macedonia": "MKD",
}

# The ten regions used in WHR reports, keyed by ISO3.
_REGIONS: dict[str, str] = {
    "Western Europe": (
        "AUT BEL CHE CYP DEU DNK ESP FIN FRA GBR GRC IRL ISL ITA LUX MLT NLD NOR PRT SWE XNC"
    ),
    "North America and ANZ": "AUS CAN NZL USA",
    "Latin America and Caribbean": (
        "ARG BLZ BOL BRA CHL COL CRI CUB DOM ECU GTM GUY HND HTI JAM MEX NIC PAN PER PRI PRY "
        "SLV SUR TTO URY VEN"
    ),
    "Central and Eastern Europe": (
        "ALB BGR BIH CZE EST HRV HUN LTU LVA MKD MNE POL ROU SRB SVK SVN XKX"
    ),
    "Commonwealth of Independent States": "ARM AZE BLR GEO KAZ KGZ MDA RUS TJK TKM UKR UZB",
    "Southeast Asia": "IDN KHM LAO MMR MYS PHL SGP THA VNM",
    "South Asia": "AFG BGD BTN IND LKA MDV NPL PAK",
    "East Asia": "CHN HKG JPN KOR MNG TWN",
    "Middle East and North Africa": (
        "ARE BHR DZA EGY IRN IRQ ISR JOR KWT LBN LBY MAR OMN PSE QAT SAU SYR TUN TUR YEM"
    ),
    "Sub-Saharan Africa": (
        "AGO BDI BEN BFA BWA CAF CIV CMR COD COG COM DJI ETH GAB GHA GIN GMB KEN LBR LSO MDG "
        "MLI MOZ MRT MUS MWI NAM NER NGA RWA SDN SEN SLE SOM SSD SWZ TCD TGO TZA UGA ZAF ZMB "
        "ZWE XSL"
    ),
}
REGION_BY_ISO3: dict[str, str] = {
    code: region for region, codes in _REGIONS.items() for code in codes.split()
}
REGIONS: list[str] = list(_REGIONS)


class UnmappedCountryError(ValueError):
    """Raised when one or more countries have no ISO3 code or region."""


def canonical_name(name: str) -> str:
    name = " ".join(str(name).split())
    return CANONICAL_NAMES.get(name, name)


def to_iso3(name: str) -> str | None:
    name = canonical_name(name)
    if name in ISO3_OVERRIDES:
        return ISO3_OVERRIDES[name]
    try:
        return pycountry.countries.lookup(name).alpha_3
    except LookupError:
        return None


def map_countries(names: list[str]) -> dict[str, tuple[str, str]]:
    """Map canonical names to (iso3, region); raise listing every unmapped name."""
    result: dict[str, tuple[str, str]] = {}
    missing: list[str] = []
    for name in sorted(set(names)):
        iso3 = to_iso3(name)
        region = REGION_BY_ISO3.get(iso3 or "")
        if iso3 is None or region is None:
            missing.append(f"{name!r} (iso3={iso3})")
        else:
            result[name] = (iso3, region)
    if missing:
        raise UnmappedCountryError(
            "Unmapped countries - add them to analysis/countries.py:\n  " + "\n  ".join(missing)
        )
    return result


# Ten WHR regions folded into eight colour groups: more than eight categorical hues
# cannot be told apart reliably, so charts colour by group and show the region on hover.
REGION_GROUP: dict[str, str] = {
    "Western Europe": "Western Europe",
    "North America and ANZ": "North America & ANZ",
    "Latin America and Caribbean": "Latin America & Caribbean",
    "Central and Eastern Europe": "Eastern Europe & CIS",
    "Commonwealth of Independent States": "Eastern Europe & CIS",
    "East Asia": "East & Southeast Asia",
    "Southeast Asia": "East & Southeast Asia",
    "South Asia": "South Asia",
    "Middle East and North Africa": "Middle East & N. Africa",
    "Sub-Saharan Africa": "Sub-Saharan Africa",
}
REGION_GROUPS: list[str] = list(dict.fromkeys(REGION_GROUP.values()))
