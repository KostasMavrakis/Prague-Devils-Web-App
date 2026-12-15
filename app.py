import dash
from dash import html, dcc, page_registry, page_container
import dash_bootstrap_components as dbc
import dash_mantine_components as dmc
import requests
from flask import request, Response, abort

LOGO = "https://pibfal.com/wp-content/uploads/2018/08/Prague-Devils-126x128.png"

# Create the dash app
app = dash.Dash(__name__, use_pages=True, external_scripts=["https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"], external_stylesheets=[dbc.themes.SOLAR, '/assets/custom.css'], meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}])

server = app.server

# ==========================================================
# CREATE PROXY ENDPOINT TO DOWNLOAD THE WEB IMAGES
# ==========================================================
@server.route("/flag-proxy")
def flag_proxy():
    url = request.args.get("url")
    if not url:
        abort(400, "Missing url parameter")

    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        content_type = resp.headers.get("Content-Type", "image/png")
        return Response(resp.content, content_type=content_type)
    except Exception as e:
        abort(502, f"Could not fetch flag: {e}")     

# Define your groups (adjust names and page paths accordingly)
page_groups = {
    "Squad": [
        {"name": "Overview", "path": "/overview"},
        {"name": "Roster", "path": "/roster"},
        {"name": "Map", "path": "/map"},
        {"name": "Coaches & Captains", "path": "/c&c"},
        {"name": "Lineup", "path": "/lineup"},
    ],
    "Results": [
        {"name": "All-time Results", "path": "/results"},
        {"name": "Goals", "path": "/goals"},
        {"name": "Fields", "path": "/fields"},
        {"name": "All Teams", "path": "/race-chart"},
    ],
    "Performance Stats": [
        {"name": "The Top", "path": "/top"},
        {"name": "Trackers", "path": "/performance"},
        {"name": "Ratings", "path": "/ratings"},
        {"name": "Expectations vs Reality", "path": "/reality_check"},    
    ],
    "Statistical Analysis": [
        {"name": "Correlation", "path": "/correlation"},
    ]
}

# Build dropdown menus for Navbar
dropdowns = []
for group, pages in page_groups.items():
    dropdowns.append(
        dbc.DropdownMenu(
            label=group,
            nav=True,
            in_navbar=True,
            children=[
                dbc.DropdownMenuItem(page["name"], href=page["path"])
                for page in pages
            ],
        )
    )

# Define the navigation bar
navbar = dbc.Navbar(
    dbc.Container(
        [
            # Left side: logo + brand
            html.A(
                dbc.Row(
                    [
                        dbc.Col(html.Img(src=LOGO, height="55px")),
                        dbc.Col(dbc.NavbarBrand("Prague Devils", className="ms-2")),
                    ],
                    align="center",
                    className="g-0",
                ),
                href="/",
                style={"textDecoration": "none"},
            ),

            # Right side: navigation items
            dbc.Nav(
                [dbc.NavItem(dbc.NavLink("Gallery", href="/", active="exact"))] + dropdowns,
                className="ms-auto",  # pushes to the right
                navbar=True,
            ),
        ]
    ),
    color="dark",
    dark=True,
    sticky="top",
)

footer = dbc.Container(
    dbc.Row(
        [
            dbc.Col(
                children=[
                # Spacer above the footer
            html.Div(style={"height": "50px"}),  # Adjust the height as needed
            # Logo and Text
            html.Div(
                children=[
                    # Web Image (via URL)
                    html.Img(
                        src=LOGO,  # Replace with your web image URL
                        alt="Club Logo",
                        style={
                            "height": "50px",  # Adjust the size of the image
                            "marginRight": "10px"  # Space between image and text
                        }
                    ),
                    # Text Field
                    html.Span(
                        "Prague Devils FC",
                        style={
                            "fontSize": "28px",  # Adjust the font size
                            "fontWeight": "bold",  # Makes the text bold
                            "verticalAlign": "middle"  # Aligns text with the image
                        }
                    )
                ],
                style={
                    "display": "flex",  # Aligns items horizontally
                    "alignItems": "left",  # Centers items vertically
                    "justifyContent": "left",  # Centers content horizontally
                }
            ),
            # Icons
            html.Div(
                children=[
                    # YouTube Icon
                    html.A(
                        href="https://youtube.com/@praguedevilsfc?si=5E4QI6BagjXgEz-W",  # Replace with your YouTube channel URL
                        target="_blank",
                        children=[
                            html.Img(
                                src="/assets/youtube.png",  # Path to YouTube logo in the assets folder
                                alt="YouTube Logo",
                                style={
                                    "height": "30px",
                                    "width": "30px",
                                    "objectFit": "contain",
                                }
                            )
                        ],
                        style={
                            "textDecoration": "none",
                            "width": "32px",
                            "height": "32px",
                            "display": "flex",
                            "alignItems": "center",
                            "justifyContent": "center",
                        }
                    ),
                    # Facebook Icon
                    html.A(
                        href="https://www.facebook.com/PragueDevilsFC",  # Replace with your Facebook page URL
                        target="_blank",
                        children=[
                            html.Img(
                                src="/assets/facebook.png",  # Path to Facebook logo in the assets folder
                                alt="Facebook Logo",
                                style={
                                    "height": "30px",
                                    "width": "30px",
                                    "objectFit": "contain",
                                }
                            )
                        ],
                        style={
                            "textDecoration": "none",
                            "width": "32px",
                            "height": "32px",
                            "display": "flex",
                            "alignItems": "center",
                            "justifyContent": "center",
                        }
                    ),
                    # Instagram Icon
                    html.A(
                        href="https://www.instagram.com/praguedevilsfc/",  # Replace with your Instagram page URL
                        target="_blank",
                        children=[
                            html.Img(
                                src="/assets/instagram.png",  # Path to Instagram logo in the assets folder
                                alt="Instagram Logo",
                                style={
                                    "height": "30px",
                                    "width": "30px",
                                    "objectFit": "contain",
                                }
                            )
                        ],
                        style={
                            "textDecoration": "none",
                            "width": "32px",
                            "height": "32px",
                            "display": "flex",
                            "alignItems": "center",
                            "justifyContent": "center",
                        }
                    ),
                ],
                style={
                    "display": "flex",
                    "alignItems": "center",
                    "gap": "18px",
                    "marginLeft": "60px",
                    "marginTop": "8px",
                }
            ),
        ],
                align="left"),
        ],
        style={
            "marginTop": "50px",  # Additional space between the footer and core components
        }
    ),
    className="footer",
    fluid=True,
)

# Overall layout
app.layout = dmc.MantineProvider(
    html.Div([
        navbar,  # Include the navigation bar
        dash.page_container,
        footer,  # Include the footer
    ])
)

# Run the dash app
if __name__ == '__main__':
    app.run(debug=True)
    #app.run_server(port=2223)
import dash
from dash import html, dcc, page_registry, page_container
import dash_bootstrap_components as dbc
import dash_mantine_components as dmc
import requests
from flask import request, Response, abort

LOGO = "https://pibfal.com/wp-content/uploads/2018/08/Prague-Devils-126x128.png"

# Create the dash app
app = dash.Dash(__name__, use_pages=True, external_scripts=["https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"], external_stylesheets=[dbc.themes.SOLAR, '/assets/custom.css'], meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}])

server = app.server

# ==========================================================
# CREATE PROXY ENDPOINT TO DOWNLOAD THE WEB IMAGES
# ==========================================================
@server.route("/flag-proxy")
def flag_proxy():
    url = request.args.get("url")
    if not url:
        abort(400, "Missing url parameter")

    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        content_type = resp.headers.get("Content-Type", "image/png")
        return Response(resp.content, content_type=content_type)
    except Exception as e:
        abort(502, f"Could not fetch flag: {e}")     

# Define your groups (adjust names and page paths accordingly)
page_groups = {
    "Squad": [
        {"name": "Overview", "path": "/overview"},
        {"name": "Roster", "path": "/roster"},
        {"name": "Map", "path": "/map"},
        {"name": "Coaches & Captains", "path": "/c&c"},
        {"name": "Lineup", "path": "/lineup"},
    ],
    "Results": [
        {"name": "All-time Results", "path": "/results"},
        {"name": "Goals", "path": "/goals"},
        {"name": "Fields", "path": "/fields"},
        {"name": "All Teams", "path": "/race-chart"},
    ],
    "Performance Stats": [
        {"name": "The Top", "path": "/top"},
        {"name": "Trackers", "path": "/performance"},
        {"name": "Ratings", "path": "/ratings"},
        {"name": "Expectations vs Reality", "path": "/reality_check"},    
    ],
    "Statistical Analysis": [
        {"name": "Correlation", "path": "/correlation"},
    ]
}

# Build dropdown menus for Navbar
dropdowns = []
for group, pages in page_groups.items():
    dropdowns.append(
        dbc.DropdownMenu(
            label=group,
            nav=True,
            in_navbar=True,
            children=[
                dbc.DropdownMenuItem(page["name"], href=page["path"])
                for page in pages
            ],
        )
    )

# Define the navigation bar
navbar = dbc.Navbar(
    dbc.Container(
        [
            # Left side: logo + brand
            html.A(
                dbc.Row(
                    [
                        dbc.Col(html.Img(src=LOGO, height="55px")),
                        dbc.Col(dbc.NavbarBrand("Prague Devils", className="ms-2")),
                    ],
                    align="center",
                    className="g-0",
                ),
                href="/",
                style={"textDecoration": "none"},
            ),

            # Right side: navigation items
            dbc.Nav(
                [dbc.NavItem(dbc.NavLink("Gallery", href="/", active="exact"))] + dropdowns,
                className="ms-auto",  # pushes to the right
                navbar=True,
            ),
        ]
    ),
    color="dark",
    dark=True,
    sticky="top",
)

footer = dbc.Container(
    dbc.Row(
        [
            dbc.Col(
                children=[
                # Spacer above the footer
            html.Div(style={"height": "50px"}),  # Adjust the height as needed
            # Logo and Text
            html.Div(
                children=[
                    # Web Image (via URL)
                    html.Img(
                        src=LOGO,  # Replace with your web image URL
                        alt="Club Logo",
                        style={
                            "height": "50px",  # Adjust the size of the image
                            "marginRight": "10px"  # Space between image and text
                        }
                    ),
                    # Text Field
                    html.Span(
                        "Prague Devils FC",
                        style={
                            "fontSize": "28px",  # Adjust the font size
                            "fontWeight": "bold",  # Makes the text bold
                            "verticalAlign": "middle"  # Aligns text with the image
                        }
                    )
                ],
                style={
                    "display": "flex",  # Aligns items horizontally
                    "alignItems": "left",  # Centers items vertically
                    "justifyContent": "left",  # Centers content horizontally
                }
            ),
            # Icons
            html.Div(
                children=[
                    # YouTube Icon
                    html.A(
                        href="https://youtube.com/@praguedevilsfc?si=5E4QI6BagjXgEz-W",  # Replace with your YouTube channel URL
                        target="_blank",
                        children=[
                            html.Img(
                                src="/assets/youtube.png",  # Path to YouTube logo in the assets folder
                                alt="YouTube Logo",
                                style={
                                    "height": "30px",
                                    "width": "30px",
                                    "objectFit": "contain",
                                }
                            )
                        ],
                        style={
                            "textDecoration": "none",
                            "width": "32px",
                            "height": "32px",
                            "display": "flex",
                            "alignItems": "center",
                            "justifyContent": "center",
                        }
                    ),
                    # Facebook Icon
                    html.A(
                        href="https://www.facebook.com/PragueDevilsFC",  # Replace with your Facebook page URL
                        target="_blank",
                        children=[
                            html.Img(
                                src="/assets/facebook.png",  # Path to Facebook logo in the assets folder
                                alt="Facebook Logo",
                                style={
                                    "height": "30px",
                                    "width": "30px",
                                    "objectFit": "contain",
                                }
                            )
                        ],
                        style={
                            "textDecoration": "none",
                            "width": "32px",
                            "height": "32px",
                            "display": "flex",
                            "alignItems": "center",
                            "justifyContent": "center",
                        }
                    ),
                    # Instagram Icon
                    html.A(
                        href="https://www.instagram.com/praguedevilsfc/",  # Replace with your Instagram page URL
                        target="_blank",
                        children=[
                            html.Img(
                                src="/assets/instagram.png",  # Path to Instagram logo in the assets folder
                                alt="Instagram Logo",
                                style={
                                    "height": "30px",
                                    "width": "30px",
                                    "objectFit": "contain",
                                }
                            )
                        ],
                        style={
                            "textDecoration": "none",
                            "width": "32px",
                            "height": "32px",
                            "display": "flex",
                            "alignItems": "center",
                            "justifyContent": "center",
                        }
                    ),
                ],
                style={
                    "display": "flex",
                    "alignItems": "center",
                    "gap": "18px",
                    "marginLeft": "60px",
                    "marginTop": "8px",
                }
            ),
        ],
                align="left"),
        ],
        style={
            "marginTop": "50px",  # Additional space between the footer and core components
        }
    ),
    className="footer",
    fluid=True,
)

# Overall layout
app.layout = dmc.MantineProvider(
    html.Div([
        navbar,  # Include the navigation bar
        dash.page_container,
        footer,  # Include the footer
    ])
)

# Run the dash app
if __name__ == '__main__':
    app.run(debug=False, host="0.0.0.0", port=8080)
    
