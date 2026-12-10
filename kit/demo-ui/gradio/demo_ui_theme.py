"""demo_ui_theme.py · demo-ui 1.0.0

Makes a Gradio app (a Hugging Face Space) look like the demo-ui page that frames it,
in either look:
  "bw"    the black-and-white redesign: rounded, ink buttons, colour only on status
  "mono"  the current Mono site: square, one red accent

Copy this file next to the Space's app.py, then (Gradio 5 or 6):

    from demo_ui_theme import make_theme
    THEME, CSS = make_theme("bw")
    demo.launch(theme=THEME, css=CSS + YOUR_CSS)        # Gradio 6
    # Gradio 5: gr.Blocks(theme=THEME, css=CSS + YOUR_CSS)

Light and dark follow the visitor's system setting, like the page around it, so leave
the Space URL in demo.config.json without ?__theme=.
"""
from __future__ import annotations

import inspect

import gradio as gr

TOKENS = {
    "bw": {
        "dark": {"bg": "#0A0A0A", "surface": "#111111", "surface_2": "#171717", "line": "rgba(255,255,255,0.10)",
                 "line_strong": "rgba(255,255,255,0.18)", "ink": "#F2F2F2", "ink_2": "rgba(255,255,255,0.74)",
                 "muted": "rgba(255,255,255,0.58)", "accent": "#F2F2F2", "on_accent": "#0A0A0A"},
        "light": {"bg": "#F3F3F1", "surface": "#FFFFFF", "surface_2": "#F7F7F5", "line": "rgba(0,0,0,0.10)",
                  "line_strong": "rgba(0,0,0,0.20)", "ink": "#111111", "ink_2": "rgba(0,0,0,0.74)",
                  "muted": "rgba(0,0,0,0.60)", "accent": "#111111", "on_accent": "#FFFFFF"},
        "radius": "lg",
    },
    "mono": {
        "dark": {"bg": "#0A0A0A", "surface": "#111111", "surface_2": "#161616", "line": "rgba(255,255,255,0.10)",
                 "line_strong": "rgba(255,255,255,0.20)", "ink": "#F0F0F0", "ink_2": "rgba(255,255,255,0.80)",
                 "muted": "rgba(255,255,255,0.55)", "accent": "#FF1E00", "on_accent": "#0A0A0A"},
        "light": {"bg": "#F0F0F0", "surface": "#FFFFFF", "surface_2": "#F7F7F7", "line": "rgba(10,10,10,0.10)",
                  "line_strong": "rgba(10,10,10,0.22)", "ink": "#0A0A0A", "ink_2": "rgba(10,10,10,0.80)",
                  "muted": "rgba(10,10,10,0.60)", "accent": "#D41900", "on_accent": "#FFFFFF"},
        "radius": "none",
    },
}

_grey = gr.themes.Color(c50="#F7F7F7", c100="#F0F0F0", c200="#DADADA", c300="#BDBDBD", c400="#8F8F8F", c500="#6B6B6B",
                        c600="#4A4A4A", c700="#2E2E2E", c800="#171717", c900="#111111", c950="#0A0A0A", name="du_grey")
_red = gr.themes.Color(c50="#FFF1EE", c100="#FFDCD5", c200="#FFB8AB", c300="#FF8A75", c400="#FF5A3D", c500="#FF1E00",
                       c600="#D41900", c700="#A81400", c800="#7A0F00", c900="#4D0900", c950="#2A0500", name="du_red")

PAIRS = [
    ("body_background_fill", "bg"), ("background_fill_primary", "surface"), ("background_fill_secondary", "surface_2"),
    ("block_background_fill", "surface"), ("panel_background_fill", "surface"), ("input_background_fill", "bg"),
    ("input_background_fill_focus", "bg"), ("body_text_color", "ink"), ("body_text_color_subdued", "muted"),
    ("block_title_text_color", "muted"), ("block_label_text_color", "muted"), ("block_info_text_color", "muted"),
    ("border_color_primary", "line"), ("block_border_color", "line"), ("input_border_color", "line_strong"),
    ("input_border_color_focus", "ink"), ("border_color_accent", "accent"), ("link_text_color", "ink_2"),
    ("link_text_color_hover", "ink"), ("link_text_color_visited", "ink_2"), ("button_primary_background_fill", "accent"),
    ("button_primary_background_fill_hover", "accent"), ("button_primary_text_color", "on_accent"),
    ("button_primary_border_color", "accent"), ("button_secondary_background_fill", "surface"),
    ("button_secondary_background_fill_hover", "surface_2"), ("button_secondary_text_color", "ink"),
    ("button_secondary_border_color", "line_strong"), ("button_secondary_border_color_hover", "ink"),
    ("code_background_fill", "surface_2"), ("accordion_text_color", "ink"), ("table_border_color", "line"),
    ("table_even_background_fill", "surface"), ("table_odd_background_fill", "surface_2"), ("color_accent", "accent"),
    ("color_accent_soft", "surface_2"), ("loader_color", "ink"),
]

CSS = """
.gradio-container { max-width: 1100px !important; }
.prose h1, .prose h2, .prose h3 { letter-spacing: -0.03em; }
.prose h1 { font-size: 28px; }
.prose code, .prose pre { font-family: var(--font-mono); }
.label-wrap span, .block-title, label > span { letter-spacing: 0.04em; }
footer { opacity: 0.6; }
"""


def make_theme(look: str = "bw") -> tuple[gr.themes.Base, str]:
    t = TOKENS["mono" if look == "mono" else "bw"]
    radius = gr.themes.sizes.radius_lg if t["radius"] == "lg" else gr.themes.sizes.radius_none
    theme = gr.themes.Base(
        primary_hue=_red if look == "mono" else _grey, secondary_hue=_grey, neutral_hue=_grey,
        radius_size=radius, spacing_size=gr.themes.sizes.spacing_md, text_size=gr.themes.sizes.text_md,
        font=(gr.themes.GoogleFont("Inter"), "Helvetica Neue", "Arial", "sans-serif"),
        font_mono=(gr.themes.GoogleFont("JetBrains Mono"), "ui-monospace", "monospace"),
    )
    values = {}
    for name, key in PAIRS:
        values[name] = t["light"][key]
        values[f"{name}_dark"] = t["dark"][key]
    known = set(inspect.signature(gr.themes.Base.set).parameters)   # versions differ in which _dark twins exist
    theme.set(**{k: v for k, v in values.items() if k in known},
              block_shadow="none", block_shadow_dark="none", button_primary_shadow="none", button_secondary_shadow="none",
              input_shadow="none", input_shadow_focus="none", block_border_width="1px", button_border_width="1px",
              block_title_text_weight="500", block_label_text_weight="500", button_large_text_weight="600",
              button_small_text_weight="500", prose_header_text_weight="700", layout_gap="16px")
    return theme, CSS
