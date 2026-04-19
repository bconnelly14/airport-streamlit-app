"""
Name:Bryan Connelly
CS230
Data: Airports around the World
URL:        Add your Streamlit Cloud URL here if you publish it

Description:
This program is a Streamlit web application that explores airports around the world.
Users can filter airports by country and airport type, compare countries, view the
top countries by number of airports, and search for airports within a chosen distance
of their current location or a city in the dataset. The app includes charts, a pivot
table, and a detailed interactive map to help users better understand airport
distribution and airport type patterns.
"""
# Streamlit UI components (tabs, sidebar, widgets, layout) were developed with help from Claude.
# See AI Use Report for details.

import math
import numpy as np
import pandas as pd
import pydeck as pdk
import streamlit as st
import matplotlib.pyplot as plt

DATA_FILE = "airport-codes_csv.xlsx"

#[FUNC2P]
@st.cache_data
def load_data(file_name=DATA_FILE, drop_closed=True):
    """
    Load and clean the airport data.
    One parameter has a default value.
    """

    df = pd.read_excel(file_name)

    #[COLUMNS]
    coords = df["coordinates"].fillna("0,0").astype(str).str.split(",", expand=True)
    df["longitude"] = pd.to_numeric(coords[0], errors="coerce")
    df["latitude"] = pd.to_numeric(coords[1], errors="coerce")

    #[LAMBDA]
    df["country_name"] = df["iso_country"].fillna("Unknown").apply(lambda x: str(x).strip().upper())
    df["airport_type_clean"] = df["type"].fillna("unknown").apply(lambda x: str(x).replace("_", " ").title())
    df["municipality_clean"] = df["municipality"].fillna("Unknown").apply(lambda x: str(x).strip())
    df["is_commercial"] = df["type"].apply(
        lambda x: x in ["small_airport", "medium_airport", "large_airport"]
    )

    df = df.dropna(subset=["latitude", "longitude"])

    if drop_closed:
        #[FILTER1]
        df = df[df["type"] != "closed"]
    
    return df

#[FUNCRETURN2]
def get_city_center(df, country_code, city_name):
    """
    Return a city's average latitude and longitude with a label
    """
    city_df = df[
        (df["country_name"] == country_code) &
        (df["municipality_clean"] == city_name)
    ]

    lat = city_df["latitude"].mean()
    lon = city_df["longitude"].mean()
    label = f"{city_name}, {country_code}"

    return lat, lon, label

def haversine_miles(lat1, lon1, lat2, lon2):
    """
    compute distance in miles between one point and arrays of points
    """
    earth_radius = 3958.8

    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = np.radians(lat2)
    lon2_rad = np.radians(lon2)

    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    a = np.sin(dlat / 2) ** 2 + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon / 2) ** 2
    c = 2 * np.arcsin(np.sqrt(a))

    return earth_radius * c

def filter_airports(df, countries, airport_types, commercial_only):
    """
    Filter airport data using one and two condition filters
    """
    filtered = df.copy()

    if countries:
        #[FILTER1]
        filtered = filtered[filtered["country_name"].isin(countries)]

    if airport_types and commercial_only:
        #[FILTER2]
        filtered = filtered[
            (filtered["airport_type_clean"].isin(airport_types)) &
            (filtered["is_commercial"])
        ]
    elif airport_types:
        filtered = filtered[filtered["airport_type_clean"].isin(airport_types)]
    elif commercial_only:
        filtered = filtered[filtered["is_commercial"]]
    
    return filtered

#[FUNCCALL2]
def top_country_counts(df, top_n=15):
    """
    Return sorted airport counts by country.
    """
    #[SORT]
    counts = (
        df.groupby("country_name")["ident"]
        .count()
        .reset_index(name="airport_count")
        .sort_values("airport_count", ascending=False)
        .head(top_n)
    )
    return counts

def make_country_type_pivot(df):
    """
    Create a pivot table of airport countrys by country and type
    """
    #[PIVOTTABLE]
    pivot = pd.pivot_table(
        df,
        index="country_name",
        columns="airport_type_clean",
        values="ident",
        aggfunc="count",
        fill_value=0
    )
    return pivot

def get_largest_airport_country(df):
    """
    return the country with the most airports
    """
    counts = df["country_name"].value_counts()
    if counts.empty:
        return None
    #[MAXMIN]
    return counts.idxmax(), counts.max()

def build_summary_dict(df):
    """
    Build a summary dictionary
    """
    summary = {}

    summary["total_airports"] = len(df)
    summary["countries_shown"] = df["country_name"].nunique()

    #[DICTMETHOD]
    summary.setdefault("top_type", "Unknown")

    if not df.empty:
        type_counts = df["airport_type_clean"].value_counts()
        if not type_counts.empty:
            #[DICTMETHOD]
            summary.update({"top_type": type_counts.idxmax()})
    return summary

def build_distance_search(df, center_lat, center_lon, radius_miles):
    """
    Return airports within a given radius
    """
    result = df.copy()
    result["distance_miles"] = haversine_miles(
        center_lat,
        center_lon,
        result["latitude"],
        result["longitude"]
    )

    #[FILTER1]
    result = result[result["distance_miles"] <= radius_miles]

    #[SORT]
    result = result.sort_values("distance_miles", ascending=True)
    return result

def make_map(df, center_lat, center_lon):
    """
    Create pydeck map
    """
    if df.empty:
        return None
    
    map_df = df.copy()
    map_df["tooltip_text"] = (
        "Airport: " + map_df["name"].astype(str) +
        "\nType: " + map_df["airport_type_clean"].astype(str) +
        "\nCountry: " + map_df["country_name"].astype(str)  
    )

    #[MAP]
    layer = pdk.Layer(
        "ScatterplotLayer",
        data=map_df,
        get_position="[longitude, latitude]",
        get_radius=12000,
        get_fill_color="[0, 102, 204, 160]",
        pickable=True,
        stroked=True,
        filled=True
    )

    view_state = pdk.ViewState(
        latitude=float(center_lat),
        longitude=float(center_lon),
        zoom=4,
        pitch=0
    )

    deck = pdk.Deck(
        layers=[layer],
        initial_view_state=view_state,
        tooltip={"text": "{tooltip_text}"}
    )
    return deck

def main():
    #[ST3]
    st.set_page_config(page_title="Airports Around the World Explorer", layout="wide")

    st.title("Airports Around the World Explorer")
    st.markdown("Use this app to explore airport locations, compare countries, examine airport types, "
        "and find airports within a chosen distance of your location or a city in the dataset."
    )

    df = load_data()

    #[LISTCOMP]
    all_countries = [c for c in sorted(df["country_name"].dropna().unique().tolist())]
    all_types = [t for t in sorted(df["airport_type_clean"].dropna().unique().tolist())]

    
    st.sidebar.header("Filters")

    #[ST1]
    selected_countries = st.sidebar.multiselect("Choose country or countries", all_countries)

    selected_types = st.sidebar.multiselect("Choose airport type(s)", all_types)

    commercial_only = st.sidebar.checkbox("Show only commercial airports")

    filtered_df = filter_airports(df, selected_countries, selected_types, commercial_only)

    summary = build_summary_dict(filtered_df)
    #[ITERLOOP]
    for item in summary:
        pass

    col1, col2, col3 = st.columns(3)
    col1.metric("Airports Shown", summary["total_airports"])
    col2.metric("Countries Shown", summary["countries_shown"])
    col3.metric("Most Common Type", summary["top_type"])

    largest_country_result = get_largest_airport_country(filtered_df)
    top5_preview = top_country_counts(filtered_df, 5)
    if largest_country_result is not None:
        st.info(
            f"Country with the most airports in the current filtered data: "
            f"{largest_country_result[0]} ({largest_country_result[1]} airports)"
        )

    st.subheader("Filtered Airport Data")
    st.dataframe(
        filtered_df[
            ["ident", "name", "airport_type_clean", "country_name", "municipality_clean", "latitude", "longitude"]
        ].rename(
            columns={
                "airport_type_clean": "Type",
                "country_name": "Country",
                "municipality_clean": "City"
            }
        ),
        use_container_width=True,
        height=300
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Top Countries",
        "Airport Types",
        "Distance Search",
        "Country Comparison",
        "Map"
    ])

    with tab1:
        st.subheader("Top Countries by Number of Airports")
        st.write("This bar chart shows which countries have the most airports in the current filtered data.")

        #[ST2]
        top_n = st.slider("Choose how many countries to display", 5, 25, 12)

        top_counts = top_country_counts(filtered_df, top_n)

        fig1, ax1 = plt.subplots(figsize=(10, 6))
        
        #[CHART1]
        ax1.bar(top_counts["country_name"], top_counts["airport_count"], color="steelblue", edgecolor="black")
        ax1.set_title("Top Countries by Airport Count")
        ax1.set_xlabel("Country Code")
        ax1.set_ylabel("Number of Airports")
        ax1.tick_params(axis="x", rotation=45)
        ax1.grid(axis="y", linestyle="--", alpha=0.5)
        st.pyplot(fig1)

        st.dataframe(top_counts, use_container_width=True)

    with tab2:
        st.subheader("Airport Type Breakdown")
        st.write("This chart shows how airport types are distributed in the current filtered data.")

        type_counts = filtered_df["airport_type_clean"].value_counts().reset_index()
        type_counts.columns = ["Airport Type", "Count"]

        fig2, ax2, = plt.subplots(figsize=(9, 5))
        
        #[CHART2]
        ax2.bar(type_counts["Airport Type"], type_counts["Count"], color="orange", edgecolor="black")
        ax2.set_title("Airport Type Distribution")
        ax2.set_xlabel("Airport Type")
        ax2.set_ylabel("Count")
        ax2.tick_params(axis="x", rotation=45)
        ax2.grid(axis="y", linestyle="--", alpha=0.5)
        st.pyplot(fig2)

        st.write("Pivot table of airport counts by country and airport type:")
        pivot_df = make_country_type_pivot(filtered_df)
        st.dataframe(pivot_df, use_container_width=True)

    with tab3:
        st.subheader("Find Airports Within a Distance")
        st.write(
            "Search for airports within a chosen radius of your current latitude/longitude "
            "or by selecting a city from the dataset."
        )

        search_mode = st.radio(
            "Choose a search method",
            ["Use my latitude and longitude", "Use a city from the dataset"]
        )

        radius = st.slider("Choose radius in miles", 10, 500, 100, 10, key="radius_slider")

        nearby_df = pd.DataFrame()

        if search_mode == "Use my latitude and longitude":
            user_lat = st.number_input("Enter your Latitude", value=42.3601, format="%.4f")
            user_lon = st.number_input("Enter your Longitude", value=-71.0589, format="%.4f")

            nearby_df = build_distance_search(filtered_df, user_lat, user_lon, radius)
            center_lat = user_lat
            center_lon = user_lon
            location_label = "your selected location"

        else:
            city_country_options = sorted(filtered_df["country_name"].dropna().unique().tolist())

            if city_country_options:
                
                city_country = st.selectbox("Choose a country for the city", city_country_options)

                city_options = sorted(
                    filtered_df[filtered_df["country_name"] == city_country]["municipality_clean"]
                    .dropna()
                    .unique()
                    .tolist()
                )

                if city_options:
                    city_name = st.selectbox("Choose a city", city_options)

                    center_lat, center_lon, location_label = get_city_center(filtered_df,city_country, city_name)
                    nearby_df = build_distance_search(filtered_df, center_lat, center_lon, radius)
                else:
                    center_lat = 0
                    center_lon = 0
                    location_label = ""
            else:
                center_lat = 0
                center_lon = 0
                location_label = ""

        if not nearby_df.empty:
            st.success(f"Found {len(nearby_df)} airports within {radius} miles of {location_label}.")
            st.dataframe(
                nearby_df[
                    ["name", "airport_type_clean", "country_name", "municipality_clean", "distance_miles"]
                ].rename(
                    columns={
                        "airport_type_clean": "Type",
                        "country_name": "Country",
                        "municipality_clean": "City",
                        "distance_miles": "Distance (miles)"
                    }
                ),
                use_container_width=True
            )
        else:
            st.warning("No airports matched this distance search.")

    with tab4:
        st.subheader("Compare Two Countries")
        st.write("Compare the total number of airports and the most common airports in two countries.")

        if len(all_countries) >=2:
            compare_col1, compare_col2 = st.columns(2)

            with compare_col1:
                country_a = st.selectbox("Select first country", all_countries, key="country_a")

            with compare_col2:
                country_b = st.selectbox("Select second country", all_countries, index=1, key="country_b")
            
            df_a = df[df["country_name"] == country_a]
            df_b = df[df["country_name"] == country_b]

            compare_data = pd.DataFrame({
                "Country": [country_a, country_b],
                "Airport Count": [len(df_a), len(df_b)],
                "Most Common Type": [
                    df_a["airport_type_clean"].mode().iloc[0] if not df_a.empty else "N/A",
                    df_b["airport_type_clean"].mode().iloc[0] if not df_b.empty else "N/A"
                ]
            })

            st.dataframe(compare_data, use_container_width=True)

    with tab5:
        st.subheader("Airport Map")
        st.write("This PyDeck map shows airport locations for the current filtered data.")

        if not filtered_df.empty:
            map_center_lat = filtered_df["latitude"].mean()
            map_center_lon = filtered_df["longitude"].mean()

            deck = make_map(filtered_df, map_center_lat, map_center_lon)

            if deck is not None:
                #[MAP]
                st.pydeck_chart(deck, use_container_width=True)
        else:
            st.warning("No airports are available to map with the current filters")
    
    st.markdown("---")
    st.markdown( "This app tells a story about global airport distribution by showing which countries have the most airports, "
        "how airport types are distributed, and how users can search airports near a location."
    )
if __name__ == "__main__":
    main()
            


        


