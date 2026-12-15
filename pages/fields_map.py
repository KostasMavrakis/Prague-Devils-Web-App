import dash
from dash import html, dcc, Input, Output, dash_table, callback
import pandas as pd
import plotly.express as px
import dash_bootstrap_components as dbc
from data_loader import load_all_time_results


# ---------------------------------------------------------
# PAGE REGISTRATION
# ---------------------------------------------------------

dash.register_page(__name__, path="/fields", name="Fields")


# ---------------------------------------------------------
# DATA LOADING AND PREPROCESSING
# ---------------------------------------------------------

df = load_all_time_results().copy()

# Exclude rows where Outcome is blank
df = df[
    df["Outcome"].notna()
    & (df["Outcome"].astype(str).str.strip() != "")
].copy()

# Convert numerical columns
for col in ["Latitude", "Longitude", "Wins", "Draws", "Losses"]:
    df[col] = pd.to_numeric(
        df[col].astype(str).str.replace(",", ".", regex=False),
        errors="coerce"
    )

# Preserve the original coordinate conversion
df["Latitude"] = df["Latitude"] / 1000
df["Longitude"] = df["Longitude"] / 1000

# Remove rows with invalid coordinates
df = df.dropna(subset=["Latitude", "Longitude"])


# ---------------------------------------------------------
# SUMMARY DATA PREPARATION
# ---------------------------------------------------------

def prepare_summary(data):

    df_grouped = data.groupby("Pitch").agg({
        "Competition": "count",
        "Wins": "sum",
        "Draws": "sum",
        "Losses": "sum",
        "Latitude": "first",
        "Longitude": "first",
    }).reset_index()

    df_grouped.rename(
        columns={"Competition": "Matches"},
        inplace=True
    )

    # Calculate results and percentages
    for result in ["Wins", "Draws", "Losses"]:
        df_grouped[result] = df_grouped.apply(
            lambda x: (
                f"{int(x[result])} "
                f"({x[result] / x['Matches']:.0%})"
                if x["Matches"] > 0 else "0 (0%)"
            ),
            axis=1
        )

    # Sort pitches alphabetically
    df_grouped = df_grouped.sort_values(
        by="Pitch"
    )

    return df_grouped


# ---------------------------------------------------------
# PAGE LAYOUT
# ---------------------------------------------------------

layout = dbc.Container([

    dbc.Row([
        dbc.Col([
            dcc.Dropdown(
                id="competition-filter",
                options=[
                    "League",
                    "Cup",
                    "Friendly",
                    "Post-Corona Tournament 2020"
                ],
                placeholder="Competition",
                value=["League"],
                clearable=False,
                multi=True,
                style={
                    "background-color": "transparent",
                    "color": "black",
                    "font-weight": "bold",
                    "width": "50%",
                },
            )
        ],
        style={
            "display": "flex",
            "flex-direction": "column",
            "gap": "8px",
            "margin-bottom": "20px"
        },
        width=12)
    ]),

    dbc.Row([

        # Interactive map
        dbc.Col([
            dcc.Graph(
                id="pitch-map",
                config={
                    "scrollZoom": True
                }
            )
        ], xs=12, sm=12, md=12, lg=6),

        # Results table
        dbc.Col([
            dash_table.DataTable(
                id="pitch-table",
                sort_action="native",
                sort_mode="single",
                style_table={
                    "overflowX": "auto"
                },
                style_cell={
                    "textAlign": "center",
                    "minWidth": "70px"
                },
                style_data={
                    "minWidth": "70px",
                    "width": "auto",
                    "maxWidth": "180px",
                    "backgroundColor": "rgb(0, 43, 54)",
                    "color": "white",
                    "border": "1px solid white",
                    "textAlign": "center",
                    "height": "auto"
                },
                style_header={
                    "backgroundColor": "rgb(0, 43, 54)",
                    "color": "white",
                    "fontWeight": "bold",
                    "textAlign": "center",
                    "whiteSpace": "normal",
                },
            )
        ], xs=12, sm=12, md=12, lg=6),

    ])

], fluid=True)


# ---------------------------------------------------------
# CALLBACK: UPDATE MAP AND TABLE
# ---------------------------------------------------------

@callback(
    Output("pitch-map", "figure"),
    Output("pitch-table", "data"),
    Output("pitch-table", "columns"),
    Input("competition-filter", "value")
)

def update_tables(selected_competition):

    filtered_df = df.copy()

    # Apply competition filter
    if selected_competition:

        if isinstance(selected_competition, str):
            selected_competition = [selected_competition]

        filtered_df = filtered_df[
            filtered_df["Competition"].isin(selected_competition)
        ]

    # Prepare summary
    summary_df = prepare_summary(filtered_df)

    # -----------------------------------------------------
    # CREATE MAP USING MAPLIBRE
    # -----------------------------------------------------

    fig = px.scatter_map(
        summary_df,

        lat="Latitude",
        lon="Longitude",

        size="Matches",
        size_max=40,

        zoom=11,

        center={
            "lat": 50.0755,
            "lon": 14.4378
        },

        height=500,

        map_style="open-street-map",

        hover_data={
            "Matches": False,
            "Wins": False,
            "Draws": False,
            "Losses": False,
            "Latitude": False,
            "Longitude": False,
        },

        template="plotly_dark"
    )

    # -----------------------------------------------------
    # MAP MARKERS AND TOOLTIP
    # -----------------------------------------------------

    fig.update_traces(

        marker=dict(
            size=14,
            color="rgb(0, 123, 164)",
            opacity=0.7,
        ),

        hovertemplate=(
            "<b><span style='font-size:16px'>%{customdata[0]}</span></b><br>"
            "Matches: %{customdata[1]}<br>"
            "Wins: %{customdata[2]}<br>"
            "Draws: %{customdata[3]}<br>"
            "Losses: %{customdata[4]}<br>"
            "<extra></extra>"
        ),

        customdata=summary_df[
            ["Pitch", "Matches", "Wins", "Draws", "Losses"]
        ].values

    )

    # -----------------------------------------------------
    # MAP LAYOUT
    # -----------------------------------------------------

    fig.update_layout(

        margin={
            "r": 0,
            "t": 0,
            "l": 0,
            "b": 0
        },

        hoverlabel=dict(
            bgcolor="white",
            font_size=12,
            font_color="black",
            bordercolor="lightgray",
        ),

        dragmode="zoom",

        uirevision="constant",

    )

    # -----------------------------------------------------
    # TABLE DATA
    # -----------------------------------------------------

    table_columns = [
        {"name": col, "id": col}
        for col in [
            "Pitch",
            "Matches",
            "Wins",
            "Draws",
            "Losses"
        ]
    ]

    table_data = summary_df[
        ["Pitch", "Matches", "Wins", "Draws", "Losses"]
    ].to_dict("records")

    return fig, table_data, table_columns
