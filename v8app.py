"""
Manhattan Coffee Shop Explorer - Version 8 (complete)

Team members: Matteo Lanaro, Vikunth Anand, and Sean Murphy
Course: CS 230, Section 3
Dataset: Manhattan Coffee Shop Violations
Data file: manhattan_coffee_shop_violations.csv
Data source: NYC Department of Health and Mental Hygiene,
    Restaurant Inspection Results via NYC Open Data
App URL: https://manhattan-coffee-shop-explorer-a4v9kunfnfzi87pd4fkwyw.streamlit.app/
Description:
    This app lets users find Manhattan coffee shops by ZIP code and
    inspection grade, see their locations on a map, explore common
    violations, and compare inspection scores for chains and independents.

AI tools used:
    We used ChatGPT to help write and debug parts of the app,
    including the filters, map, and charts. We tested the changes
    as we built the app.

    We used Claude Code to organize the app versions on GitHub
    and update the Streamlit deployment.
"""

import matplotlib.pyplot as plt
import pandas as pd
import pydeck as pdk
import streamlit as st

# REWRITE: the AI's version typed the grade list twice (in the dropdown and in
# the Ungraded check) and drew every map dot in the same green.
# Now this one dictionary holds the grades (keys) and their map colors as
# [red, green, blue] (values). The dropdown, the Ungraded rule and the map
# colors all read from it.
GRADE_COLORS = {
    "A": [46, 160, 90],
    "B": [230, 175, 45],
    "C": [220, 75, 70],
    "Ungraded": [150, 150, 150],
}


# Both charts are horizontal bar charts, so they share one function.
# color has a default, so a chart only passes a color if it wants a different one.
def show_bar_chart(data, title, xlabel, color="#47976D"):
    plt.figure()
    data.plot(kind="barh", color=color, title=title)
    plt.xlabel(xlabel)
    st.pyplot(plt.gcf())


# Read the CSV into a DataFrame. The ZIP codes are read as text, not numbers.
dfViolations = pd.read_csv("manhattan_coffee_shop_violations.csv", dtype={"zipcode": "string"})
# Reading ZIP codes as text still showed "10001.0", so cut off the ".0" ending.
dfViolations["zipcode"] = dfViolations["zipcode"].str.removesuffix(".0")

# Each row is one inspection record, so keep one row per shop (camis).
dfShops = dfViolations.drop_duplicates(subset="camis").copy()
# Any grade that is not a key in GRADE_COLORS (like N, Z or blank) becomes Ungraded.
dfShops["grade"] = dfShops["grade"].apply(lambda x: x if x in GRADE_COLORS else "Ungraded")

st.title("Manhattan Coffee Shop Explorer")
st.caption("The data reflects the most recent inspection in the dataset for each shop.")
st.write(f"Original CSV rows: {len(dfViolations):,}")
st.write(f"Unique shops: {len(dfShops):,}")

zipOptions = sorted(dfShops["zipcode"].dropna().unique())
selectedZip = st.selectbox("Choose a ZIP code", zipOptions)

# The grade choices come from the dictionary keys: A, B, C and Ungraded.
gradeOptions = ["All grades"] + list(GRADE_COLORS)
selectedGrade = st.selectbox("Choose an inspection grade", gradeOptions)

# Grade breakdown for every shop in the ZIP code, even if one grade is selected.
dfZip = dfShops[dfShops["zipcode"] == selectedZip]

# Build a list of dictionaries, one per grade, like {"grade": "A", "count": 65}.
gradeBreakdown = []
for grade in GRADE_COLORS:
    count = len(dfZip[dfZip["grade"] == grade])
    gradeBreakdown.append({"grade": grade, "count": count})

# Loop through the list to build one line of text, like "A: 65, B: 0, ...".
breakdownText = ""
for item in gradeBreakdown:
    breakdownText = breakdownText + f"{item['grade']}: {item['count']}   "
st.write(f"Grades for all shops in ZIP {selectedZip}:  {breakdownText}")

# Filter the shops in this ZIP code by the chosen grade.
dfMatch = dfZip
if selectedGrade != "All grades":
    dfMatch = dfMatch[dfMatch["grade"] == selectedGrade]

# Lowest (best) inspection scores first.
dfMatch = dfMatch.sort_values("score")

shopCount = len(dfMatch)
if shopCount == 1:
    st.write("1 shop found")
else:
    st.write(f"{shopCount} shops found")

if shopCount == 0:
    st.info("No shops match this ZIP code and grade.")
else:
    st.dataframe(dfMatch[["dba", "building", "street", "grade", "score"]])

# The map needs a location, so skip shops with a blank or 0 latitude or longitude.
dfMap = dfMatch.dropna(subset=["latitude", "longitude"])
dfMap = dfMap[(dfMap["latitude"] != 0) & (dfMap["longitude"] != 0)].copy()

if len(dfMap) > 0:
    st.subheader("Shop locations")
    st.caption("Green = A, Yellow = B, Red = C, Gray = Ungraded")
    # Look up each shop's grade in GRADE_COLORS to get its dot color.
    dfMap["color"] = dfMap["grade"].map(GRADE_COLORS)

    # One dot per shop. Hovering over a dot shows the shop's name and grade.
    dots = pdk.Layer(
        "ScatterplotLayer",
        data=dfMap[["dba", "grade", "latitude", "longitude", "color"]],
        get_position="[longitude, latitude]",
        get_fill_color="color",
        get_radius=30,
        pickable=True,
    )

    # Center the map on the average location of the shops.
    view = pdk.ViewState(
        latitude=dfMap["latitude"].mean(),
        longitude=dfMap["longitude"].mean(),
        zoom=13,
    )

    st.pydeck_chart(
        pdk.Deck(
            layers=[dots],
            initial_view_state=view,
            tooltip={"text": "{dba}\nGrade: {grade}"},
        )
    )
elif shopCount > 0:
    st.info("These shops have no coordinates to show on the map.")

st.subheader("Most common violations")
topN = st.slider("How many violation types to show?", 3, 15, 5)

# Keep only the violation rows for the shops that matched.
dfMatchViolations = dfViolations.merge(dfMatch[["camis"]], on="camis")
codes = dfMatchViolations["violation_code"].dropna()

if len(codes) == 0:
    st.info("No violation codes were recorded for these shops.")
else:
    # Way 1: count each violation code with a loop and a dictionary.
    loopCounts = {}
    for code in codes:
        if code in loopCounts:
            loopCounts[code] = loopCounts[code] + 1
        else:
            loopCounts[code] = 1

    # Way 2: count the same codes with pandas.
    pandasCounts = codes.value_counts()

    # Both ways should give the same number for every code.
    if loopCounts == pandasCounts.to_dict():
        st.caption("Check passed: the loop count matches the pandas count.")
    else:
        st.warning("The loop count and the pandas count do not match.")

    # Sort so the most common code is drawn at the top of the bar chart.
    topCounts = pandasCounts.head(topN).sort_values(ascending=True)
    show_bar_chart(topCounts, "Most common violation codes", "Number of citations")

st.subheader("Chains vs. independent shops")
st.caption("Manhattan-wide comparison. Lower inspection scores are better.")

minimumLocations = st.slider("Minimum locations to count as a chain", 2, 20, 5)

dfComparison = dfShops.copy()
# Clean shop names: remove extra spaces and make them uppercase,
# so "Starbucks " and "STARBUCKS" count as the same brand.
dfComparison["brand"] = dfComparison["dba"].fillna("").str.strip().str.upper()
# Group names like STARBUCKS COFFE #55085 under STARBUCKS.
dfComparison["brand"] = dfComparison["brand"].apply(
    lambda x: "STARBUCKS" if x.startswith("STARBUCKS ") else x
)

# A brand with at least minimumLocations shops counts as a chain.
locationCounts = dfComparison[dfComparison["brand"] != ""]["brand"].value_counts()
chainNames = locationCounts[locationCounts >= minimumLocations].index.tolist()

selectedChains = st.multiselect("Choose chains to compare", chainNames, default=chainNames[:4])

# Every shop that is not a chain goes into "All independents".
dfComparison["group"] = dfComparison["brand"].apply(
    lambda x: x if x in chainNames else "All independents"
)
keepGroups = selectedChains + ["All independents"]
dfComparison = dfComparison[dfComparison["group"].apply(lambda x: x in keepGroups)]

# Only shops with a letter grade and a score count toward the averages.
dfGraded = dfComparison[dfComparison["grade"] != "Ungraded"].dropna(subset=["score"])

if len(dfGraded) == 0:
    st.info("No inspection scores are available for this comparison.")
else:
    # Pandas average score for each group.
    pandasAverages = dfGraded.groupby("group")["score"].mean()

    # Work out each group's average by hand: add up the scores and count
    # the shops for each group, then divide total by count.
    scoreTotals = {}
    scoreCounts = {}
    for index, row in dfGraded.iterrows():
        group = row["group"]
        if group not in scoreTotals:
            scoreTotals[group] = 0
            scoreCounts[group] = 0
        scoreTotals[group] = scoreTotals[group] + row["score"]
        scoreCounts[group] = scoreCounts[group] + 1

    # Compare each loop average with the pandas average.
    allMatch = True
    for group in scoreTotals:
        loopAverage = scoreTotals[group] / scoreCounts[group]
        if round(loopAverage, 2) != round(pandasAverages[group], 2):
            allMatch = False

    if allMatch:
        st.caption("Check passed: the loop averages match the pandas averages.")
    else:
        st.warning("The loop averages and the pandas averages do not match.")

    # Sort so the lowest (best) average is drawn at the top of the bar chart.
    sortedAverages = pandasAverages.sort_values(ascending=False)
    show_bar_chart(sortedAverages, "Average inspection score", "Average inspection score")
