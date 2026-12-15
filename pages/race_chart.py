import base64
import io
from functools import lru_cache
import dash
from dash import Input, Output, callback, dcc, html
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.graph_objects as go
import requests
from PIL import Image, ImageChops
from data_loader import load_race_chart_data, load_race_team_rankings

# ==========================================================
# PAGE INITIALIZATION
# ==========================================================

dash.register_page(__name__, path="/race-chart", name="Race Chart")


# ==========================================================
# RACE CHART DATA
# ==========================================================

race_df = load_race_chart_data().copy()
race_df.columns = race_df.columns.astype(str).str.strip()

race_required_columns = ["Year", "Team", "Logo", "% of Total"]
race_missing_columns = [
    column for column in race_required_columns if column not in race_df.columns
]
if race_missing_columns:
    raise ValueError(
        f"Missing columns in Race Chart worksheet: {race_missing_columns}"
    )

# Optional tooltip fields are created before any conversion.
for column in ["Matches", "Total Points", "Average Points"]:
    if column not in race_df.columns:
        race_df[column] = None

race_df["% of Total"] = race_df["% of Total"].astype(str).str.replace("%", "").str.replace(',', '.').astype(float)

race_df["Average Points"] = race_df["Average Points"].astype(str).str.replace(',', '.').astype(float)/100

race_df = race_df.dropna(subset=["Year", "Team"]).copy()
race_df["Team"] = race_df["Team"].astype(str).str.strip()


# ==========================================================
# TEAM RANKINGS DATA
# ==========================================================

rankings_df = load_race_team_rankings().copy()
rankings_df.columns = rankings_df.columns.astype(str).str.strip()

ranking_columns = [
    "Competition",
    "Ranking",
    "Team",
    "Team Logo",
    "Matches",
    "Wins",
    "Draws",
    "Losses",
    "Goals Scored",
    "Goals Conceded",
    "Goals Difference",
    "Points",
]

AGGREGATE_COLUMNS = [
    "Matches",
    "Wins",
    "Draws",
    "Losses",
    "Goals Scored",
    "Goals Conceded",
    "Goals Difference",
    "Points",
]

ranking_missing_columns = [
    column for column in ranking_columns if column not in rankings_df.columns
]
if ranking_missing_columns:
    raise ValueError(
        "Missing columns in Team Rankings worksheet: "
        f"{ranking_missing_columns}"
    )

rankings_df = rankings_df[ranking_columns].copy()
rankings_df["Competition"] = rankings_df["Competition"].fillna("").astype(str).str.strip()
rankings_df["Team"] = rankings_df["Team"].fillna("").astype(str).str.strip()
rankings_df = rankings_df[(rankings_df["Competition"] != "") & (rankings_df["Team"] != "")].copy()


# ==========================================================
# SHARED HELPERS
# ==========================================================

def year_sort_key(value):
    try:
        return (0, float(value))
    except (ValueError, TypeError):
        return (1, str(value))


def format_tooltip_value(value, decimals=2):
    if value is None or pd.isna(value) or str(value).strip() == "":
        return "—"
    try:
        numeric_value = float(str(value).replace(",", "."))
        if decimals == 0:
            return f"{numeric_value:,.0f}"
        return f"{numeric_value:,.{decimals}f}"
    except (ValueError, TypeError):
        return str(value)


def display_cell(value, whole_number=False):
    if value is None or pd.isna(value) or str(value).strip() == "":
        return "—"

    if whole_number:
        try:
            return f"{float(value):,.0f}"
        except (ValueError, TypeError):
            pass

    return str(value)


# ==========================================================
# LOGO HANDLING
# ==========================================================

@lru_cache(maxsize=512)
def get_logo_source(url):
    """Download a logo and place it proportionally on a shared transparent canvas."""
    if url is None or str(url).strip().lower() in {"", "nan", "none"}:
        return None

    url = str(url).strip()
    try:
        response = requests.get(
            url,
            timeout=12,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        response.raise_for_status()

        image = Image.open(io.BytesIO(response.content)).convert("RGBA")

        # Crop transparent margins, but preserve the logo's original proportions.
        alpha_bbox = image.getchannel("A").getbbox()
        if alpha_bbox:
            image = image.crop(alpha_bbox)

        # Crop plain white outer margins when present. This helps logos from
        # different providers occupy a more consistent visible area.
        rgb = image.convert("RGB")
        difference = ImageChops.difference(
            rgb, Image.new("RGB", rgb.size, (255, 255, 255))
        )
        difference = difference.point(lambda pixel: 0 if pixel < 22 else 255)
        white_bbox = difference.getbbox()
        if white_bbox:
            image = image.crop(white_bbox)

        # Common source canvas. thumbnail() never distorts the logo.
        canvas_size = (480, 180)
        image.thumbnail((440, 150), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", canvas_size, (255, 255, 255, 0))
        canvas.alpha_composite(
            image,
            ((canvas_size[0] - image.width) // 2,
             (canvas_size[1] - image.height) // 2),
        )

        output = io.BytesIO()
        canvas.save(output, format="PNG", optimize=True)
        encoded = base64.b64encode(output.getvalue()).decode("ascii")
        return f"data:image/png;base64,{encoded}"

    except Exception as error:
        print(f"Could not load/normalize logo: {url} | Error: {error}")
        return None


# Load each unique image only once per server process.
race_logo_urls = race_df["Logo"].dropna().astype(str).unique()
race_logo_sources = {url: get_logo_source(url) for url in race_logo_urls}
race_df["LogoSource"] = race_df["Logo"].map(
    lambda value: race_logo_sources.get(str(value)) if pd.notna(value) else None
)

rankings_logo_urls = rankings_df["Team Logo"].dropna().astype(str).unique()
rankings_logo_sources = {
    url: get_logo_source(url) for url in rankings_logo_urls
}
rankings_df["LogoSource"] = rankings_df["Team Logo"].map(
    lambda value: rankings_logo_sources.get(str(value)) if pd.notna(value) else None
)


# ==========================================================
# RACE CHART SETTINGS
# ==========================================================

DEFAULT_COLOR = "rgb(228, 155, 88)"
DEVILS_COLOR = "rgb(74, 112, 46)"

available_years = sorted(race_df["Year"].dropna().unique(), key=year_sort_key)
max_teams = (
    race_df.groupby("Year")["Team"].nunique().max()
    if not race_df.empty else 0
)
CHART_HEIGHT = max(560, int(max_teams * 68 + 190))

# Logo position remains in the dedicated left-hand column.
LOGO_X = -5.35

# Keep the horizontal logo width in the chart's fixed x-axis units. Since the
# x-axis range is identical in every frame, this width does not change as bars
# animate. The vertical size is converted from pixels to y-axis units per frame
# so it remains visually constant when a year has a different team count.
LOGO_WIDTH = 7.80
LOGO_PIXEL_HEIGHT = 36

# Keep the plot geometry fixed so the pixel-to-axis conversion is stable.
PLOT_MARGIN_LEFT = 220
PLOT_MARGIN_RIGHT = 110
PLOT_MARGIN_TOP = 120
PLOT_MARGIN_BOTTOM = 50


def create_race_chart():
    if race_df.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="No data available.", x=0.5, y=0.5,
            xref="paper", yref="paper", showarrow=False,
            font=dict(color="white", size=18),
        )
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        return fig

    max_value = max(0, float(race_df["% of Total"].max()))
    x_axis_max = max_value + max(15, max_value * 0.25)
    x_axis_min = -5.75
    x_axis_span = x_axis_max - x_axis_min

    plot_height_px = max(
        1, CHART_HEIGHT - PLOT_MARGIN_TOP - PLOT_MARGIN_BOTTOM
    )

    frames = []

    for year in available_years:
        year_df = race_df[race_df["Year"] == year].copy()
        year_df = year_df.sort_values("% of Total", ascending=False)

        teams = year_df["Team"].tolist()
        percentages = year_df["% of Total"].tolist()
        y_positions = list(range(len(year_df)))
        team_count = max(1, len(year_df))

        colors = [
            DEVILS_COLOR if team.casefold() == "prague devils" else DEFAULT_COLOR
            for team in teams
        ]

        # The x-axis range is fixed across all years, so LOGO_WIDTH remains
        # visually stable as the bars change. Convert the desired logo height
        # from pixels to y-axis units per frame to compensate for varying team
        # counts while keeping the on-screen height consistent.
        logo_sizex = LOGO_WIDTH
        logo_sizey = (LOGO_PIXEL_HEIGHT / plot_height_px) * team_count

        images = []
        for position, (_, row) in enumerate(year_df.iterrows()):
            source = row["LogoSource"]
            if not source:
                continue

            images.append(
                dict(
                    source=source,
                    x=LOGO_X,
                    y=position,
                    xref="x",
                    yref="y",
                    sizex=logo_sizex,
                    sizey=logo_sizey,
                    xanchor="left",
                    yanchor="middle",
                    sizing="contain",  # preserve each logo's aspect ratio
                    opacity=1,
                    layer="above",
                )
            )

        customdata = []
        for _, row in year_df.iterrows():
            customdata.append([
                str(row["Team"]),
                str(year),
                format_tooltip_value(row["Matches"], 0),
                format_tooltip_value(row["Total Points"], 0),
                format_tooltip_value(row["Average Points"], 2),
            ])

        bar_trace = go.Bar(
            x=percentages,
            y=y_positions,
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            text=[f"{value:.2f}%" for value in percentages],
            texttemplate="%{text}",
            textposition="outside",
            textfont=dict(color="white", size=14, family="Arial"),
            cliponaxis=False,
            customdata=customdata,
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "<b>Year:</b> %{customdata[1]}<br>"
                "<b>Matches:</b> %{customdata[2]}<br>"
                "<b>Total Points:</b> %{customdata[3]}<br>"
                "<b>Average Points:</b> %{customdata[4]}"
                "<extra></extra>"
            ),
        )

        frames.append(
            go.Frame(
                name=str(year),
                data=[bar_trace],
                traces=[0],
                layout=go.Layout(
                    images=images,
                    title=dict(
                        text=str(year), x=0.5, xanchor="center",
                        y=0.97, yanchor="top",
                        font=dict(color="white", size=28, family="Arial"),
                    ),
                    yaxis=dict(
                        tickmode="array",
                        tickvals=y_positions,
                        ticktext=teams,
                        range=[len(teams) - 0.5, -0.5],
                        autorange=False,
                    ),
                ),
            )
        )

    first_frame = frames[0]
    first_teams = list(first_frame.layout.yaxis.ticktext)

    fig = go.Figure(data=first_frame.data, frames=frames)
    fig.update_layout(
        autosize=True,
        height=CHART_HEIGHT,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white", family="Arial"),
        hoverlabel=dict(
            bgcolor="white",
            bordercolor="rgb(74, 112, 46)",
            font=dict(color="black", family="Arial", size=13),
            align="left",
        ),
        xaxis=dict(
            range=[x_axis_min, x_axis_max],
            showgrid=False, showline=False, zeroline=False,
            visible=False, fixedrange=True,
        ),
        yaxis=dict(
            tickmode="array",
            tickvals=list(range(len(first_teams))),
            ticktext=first_teams,
            range=[len(first_teams) - 0.5, -0.5],
            autorange=False,
            showgrid=False,
            showline=False,
            tickfont=dict(color="white", size=11, family="Arial"),
            ticklabelstandoff=10,
            ticklabeloverflow="hide past div",
            automargin=True,
        ),
        title=dict(
            text=str(available_years[0]),
            x=0.5, xanchor="center", y=0.97, yanchor="top",
            font=dict(color="white", size=28, family="Arial"),
        ),
        margin=dict(
            l=PLOT_MARGIN_LEFT,
            r=PLOT_MARGIN_RIGHT,
            t=PLOT_MARGIN_TOP,
            b=PLOT_MARGIN_BOTTOM,
        ),
        bargap=0.25,
        showlegend=False,
        images=first_frame.layout.images,
        updatemenus=[
            dict(
                type="buttons",
                direction="left",
                showactive=False,
                x=0.02, y=1.15,
                xanchor="left", yanchor="top",
                buttons=[
                    dict(
                        label="▶ Play",
                        method="animate",
                        args=[None, dict(
                            frame=dict(duration=1000, redraw=True),
                            transition=dict(duration=500, easing="cubic-in-out"),
                            fromcurrent=True,
                            mode="immediate",
                        )],
                    ),
                    dict(
                        label="❚❚ Pause",
                        method="animate",
                        args=[[None], dict(
                            frame=dict(duration=0, redraw=True),
                            mode="immediate",
                            transition=dict(duration=0),
                        )],
                    ),
                ],
            )
        ],
        sliders=[
            dict(
                active=0,
                x=0.05, y=-0.12, len=0.90,
                currentvalue=dict(visible=False),
                steps=[
                    dict(
                        label=str(year),
                        method="animate",
                        args=[[str(year)], dict(
                            frame=dict(duration=500, redraw=True),
                            transition=dict(duration=500),
                            mode="immediate",
                        )],
                    )
                    for year in available_years
                ],
            )
        ],
    )
    return fig


# ==========================================================
# TEAM RANKINGS TABLE
# ==========================================================

TABLE_HEADERS = [
    "Ranking", "Team", "Team Logo", "Matches", "Wins", "Draws",
    "Losses", "Goals Scored", "Goals Conceded", "Goals Difference", "Points",
]

AGGREGATE_COLUMNS = [
    "Matches",
    "Wins",
    "Draws",
    "Losses",
    "Goals Scored",
    "Goals Conceded",
    "Goals Difference",
    "Points",
]


def create_all_competitions_rankings():
    """
    Create one aggregated row per team across all competitions.

    Rows with blank or non-numeric Points are excluded before aggregation.
    All requested numerical columns are summed.
    """

    aggregate_df = rankings_df.copy()

    # Convert the numerical fields to numbers.
    # This also handles values stored as strings with decimal commas.
    for column in AGGREGATE_COLUMNS:
        aggregate_df[column] = pd.to_numeric(
            aggregate_df[column]
            .astype(str)
            .str.replace(",", ".", regex=False)
            .str.strip(),
            errors="coerce",
        )

    # Exclude records where Points is blank or cannot be converted to a number.
    aggregate_df = aggregate_df.dropna(subset=["Points"]).copy()

    if aggregate_df.empty:
        return pd.DataFrame(
            columns=TABLE_HEADERS + ["LogoSource"]
        )

    # Find the most frequently used nonblank logo for each team.
    # This avoids losing a team's logo if some competition records have blanks.
    logo_by_team = (
        aggregate_df[
            aggregate_df["LogoSource"].notna()
            & (aggregate_df["LogoSource"].astype(str).str.strip() != "")
        ]
        .groupby("Team")["LogoSource"]
        .agg(lambda logos: logos.value_counts().index[0])
    )

    # Sum all numerical statistics for each team.
    aggregated = (
        aggregate_df
        .groupby("Team", as_index=False)[AGGREGATE_COLUMNS]
        .sum()
    )

    # Sort by aggregated points, highest first.
    # Team name provides a consistent secondary sort for tied points.
    aggregated = aggregated.sort_values(
        by=["Points", "Team"],
        ascending=[False, True],
        kind="stable",
    ).reset_index(drop=True)

    # Assign sequential ranking numbers: 1, 2, 3, ...
    aggregated["Ranking"] = range(1, len(aggregated) + 1)

    # Attach the selected logo for each team.
    aggregated["LogoSource"] = aggregated["Team"].map(logo_by_team)

    # Return the actual DataFrame columns.
    return aggregated[
        [
            "Ranking",
            "Team",
            "LogoSource",
            "Matches",
            "Wins",
            "Draws",
            "Losses",
            "Goals Scored",
            "Goals Conceded",
            "Goals Difference",
            "Points",
        ]
    ]

def create_rankings_table(selected_competition):
    if selected_competition and selected_competition != "ALL":
        display_df = rankings_df[
            rankings_df["Competition"] == selected_competition
        ].copy()
    else:
        # Use the aggregated, one-row-per-team rankings.
        display_df = create_all_competitions_rankings()

    # Preserve the source order; it may already encode the ranking position.
    header_style = {
        "color": "white", "fontWeight": "bold", "backgroundColor": "transparent",
        "border": "1px solid white", "textAlign": "center",
        "verticalAlign": "middle", "whiteSpace": "nowrap", "padding": "10px 12px",
    }
    cell_style = {
        "color": "white", "fontWeight": "bold", "backgroundColor": "transparent",
        "border": "1px solid white", "textAlign": "center",
        "verticalAlign": "middle", "padding": "8px 10px",
    }

    # Keep the Team Logo column, but leave its header blank.
    header = html.Thead(
        html.Tr([
            html.Th(
                "" if column == "Team Logo" else column,
                style=header_style,
            )
            for column in TABLE_HEADERS
        ])
    )

    body_rows = []

    for _, row in display_df.iterrows():

        is_devils = (
            str(row["Team"]).strip().casefold() == "prague devils"
        )

        row_background = (
            "rgba(74, 112, 46, 0.42)"
            if is_devils
            else "transparent"
        )

        row_cell_style = {
            **cell_style,
            "backgroundColor": row_background,
        }

        logo = row.get("LogoSource")

        logo_cell = (
            html.Img(
                src=logo,
                alt=f"{row['Team']} logo",
                style={
                    "width": "68px",
                    "height": "52px",
                    "objectFit": "contain",
                    "display": "block",
                    "margin": "auto",
                },
            )
            if logo
            else "—"
        )

        cells = []

        for column in TABLE_HEADERS:

            if column == "Team Logo":
                value = logo_cell
            else:
                value = display_cell(row[column])

            cells.append(
                html.Td(
                    value,
                    style=row_cell_style,
                )
            )

        body_rows.append(html.Tr(cells))

    if not body_rows:

        body_rows.append(
            html.Tr([
                html.Td(
                    "No teams found for this competition.",
                    colSpan=len(TABLE_HEADERS),
                    style={
                        **cell_style,
                        "padding": "18px",
                    },
                )
            ])
        )

    table = dbc.Table(
        [header, html.Tbody(body_rows)],
        bordered=True,
        hover=False,
        striped=False,
        responsive=True,
        className="team-rankings-table",
        style={
            "width": "100%",
            "backgroundColor": "transparent",
            "color": "white",
            "borderColor": "white",
            "marginBottom": "0",
        },
    )

    return html.Div(
        table,
        style={
            "width": "100%",
            "overflowX": "auto",
        },
    )


competitions = sorted(
    rankings_df["Competition"].dropna().unique().tolist(),
    key=lambda value: str(value).casefold(),
)
competition_options = [{"label": "All-time", "value": "ALL"}] + [
    {"label": competition, "value": competition}
    for competition in competitions
]


# ==========================================================
# PAGE LAYOUT
# ==========================================================

layout = dbc.Container(
    [
        dbc.Row(
            [
                dbc.Col(
                    dcc.RadioItems(
                        id="race-chart-view-toggle",
                        options=[
                            {"label": "Race Chart", "value": "race"},
                            {"label": "Team Rankings", "value": "rankings"},
                        ],
                        value="race",
                        inline=True,
                        labelStyle={
                            "display": "inline-block",
                            "color": "white",
                            "fontWeight": "bold",
                            "marginRight": "22px",
                            "cursor": "pointer",
                        },
                        inputStyle={"marginRight": "7px", "accentColor": "rgb(74, 112, 46)"},
                        style={"textAlign": "center", "marginBottom": "22px"},
                    ),
                    width=12,
                )
            ]
        ),

        # Race chart view: its Plotly play/pause buttons and year slider
        # are part of this graph and disappear with this container.
        html.Div(
            dcc.Graph(
                id="race-bar-chart",
                figure=create_race_chart(),
                config={"responsive": True, "displayModeBar": False},
                style={"width": "100%"},
            ),
            id="race-chart-view-container",
            style={"display": "block"},
        ),

        # Rankings view: competition filter and table are only shown here.
        html.Div(
            [
                dbc.Row(
                    [
                        dbc.Col(
                            dcc.Dropdown(
                                id="team-rankings-competition-filter",
                                options=competition_options,
                                value="2026 - 2027",
                                clearable=False,
                                searchable=True,
                                placeholder="Season",
                                style={
                                    "background-color": "transparent",
                                    "color": "black",
                                    "font-weight": "bold",
                                    "width": "180px",
                                    },
                            ),
                            xs=12,
                            sm=6,
                            md=4,
                            lg=2,
                            xl=2,
                        )
                    ],
                    justify="center",
                    className="mb-3",
                ),
                html.Div(
                    create_rankings_table("ALL"),
                    id="team-rankings-table-container",
                ),
            ],
            id="team-rankings-view-container",
            style={"display": "none"},
        ),
    ],
    fluid=True,
    className="mt-4",
)


# ==========================================================
# VIEW TOGGLE CALLBACK
# ==========================================================

@callback(
    Output("race-chart-view-container", "style"),
    Output("team-rankings-view-container", "style"),
    Input("race-chart-view-toggle", "value"),
)
def toggle_race_chart_view(selected_view):
    if selected_view == "rankings":
        return {"display": "none"}, {"display": "block"}
    return {"display": "block"}, {"display": "none"}


# ==========================================================
# COMPETITION FILTER CALLBACK
# ==========================================================

@callback(
    Output("team-rankings-table-container", "children"),
    Input("team-rankings-competition-filter", "value"),
)
def update_team_rankings_table(selected_competition):
    return create_rankings_table(selected_competition)
