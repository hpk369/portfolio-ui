"""hk_theme.py · kit-demo v1.0.0

The portfolio's "Mono" look for Gradio apps (Hugging Face Spaces), so a Space
reads as part of the same site as the demo page around it: near-black ground,
white text at fixed opacities, one red accent, Inter, square corners, no shadows.

Copy this file next to the Space's app.py, then (Gradio 6, where theme and css
belong to launch()):

    from hk_theme import HK_THEME, HK_CSS
    demo.launch(theme=HK_THEME, css=HK_CSS + YOUR_CSS)

Light mode follows the visitor's system setting, as on the demo pages.
"""
from __future__ import annotations

import inspect

import gradio as gr

# Tokens, kept in step with kit/css/tokens.css and kit/demo/hk-demo.css.
DARK = {
    "bg": "#0A0A0A",
    "surface": "#111111",
    "surface_2": "#161616",
    "line": "rgba(255,255,255,0.10)",
    "line_strong": "rgba(255,255,255,0.20)",
    "ink": "#F0F0F0",
    "ink_2": "rgba(255,255,255,0.80)",
    "muted": "rgba(255,255,255,0.55)",
    "accent": "#FF1E00",
    "on_accent": "#0A0A0A",
}
LIGHT = {
    "bg": "#F0F0F0",
    "surface": "#FFFFFF",
    "surface_2": "#F7F7F7",
    "line": "rgba(10,10,10,0.10)",
    "line_strong": "rgba(10,10,10,0.22)",
    "ink": "#0A0A0A",
    "ink_2": "rgba(10,10,10,0.80)",
    "muted": "rgba(10,10,10,0.60)",
    "accent": "#D41900",
    "on_accent": "#FFFFFF",
}

_red = gr.themes.Color(
    c50="#FFF1EE", c100="#FFDCD5", c200="#FFB8AB", c300="#FF8A75", c400="#FF5A3D",
    c500="#FF1E00", c600="#D41900", c700="#A81400", c800="#7A0F00", c900="#4D0900", c950="#2A0500",
    name="hk_red",
)
_grey = gr.themes.Color(
    c50="#F7F7F7", c100="#F0F0F0", c200="#DADADA", c300="#BDBDBD", c400="#8F8F8F",
    c500="#6B6B6B", c600="#4A4A4A", c700="#2E2E2E", c800="#161616", c900="#111111", c950="#0A0A0A",
    name="hk_grey",
)


def _pair(key: str) -> tuple[str, str]:
    return LIGHT[key], DARK[key]


def _theme() -> gr.themes.Base:
    theme = gr.themes.Base(
        primary_hue=_red,
        secondary_hue=_grey,
        neutral_hue=_grey,
        radius_size=gr.themes.sizes.radius_none,
        spacing_size=gr.themes.sizes.spacing_md,
        text_size=gr.themes.sizes.text_md,
        font=(gr.themes.GoogleFont("Inter"), "Helvetica Neue", "Arial", "sans-serif"),
        font_mono=(gr.themes.GoogleFont("JetBrains Mono"), "ui-monospace", "monospace"),
    )
    values: dict[str, str] = {}

    def both(name: str, key: str) -> None:
        light, dark = _pair(key)
        values[name] = light
        values[f"{name}_dark"] = dark

    both("body_background_fill", "bg")
    both("background_fill_primary", "surface")
    both("background_fill_secondary", "surface_2")
    both("block_background_fill", "surface")
    both("panel_background_fill", "surface")
    both("input_background_fill", "surface_2")
    both("input_background_fill_focus", "surface_2")
    both("body_text_color", "ink")
    both("body_text_color_subdued", "muted")
    both("block_title_text_color", "muted")
    both("block_label_text_color", "muted")
    both("block_info_text_color", "muted")
    both("border_color_primary", "line")
    both("block_border_color", "line")
    both("input_border_color", "line_strong")
    both("input_border_color_focus", "accent")
    both("border_color_accent", "accent")
    both("link_text_color", "ink_2")
    both("link_text_color_hover", "ink")
    both("link_text_color_visited", "ink_2")
    both("button_primary_background_fill", "accent")
    both("button_primary_background_fill_hover", "accent")
    both("button_primary_text_color", "on_accent")
    both("button_primary_border_color", "accent")
    both("button_secondary_background_fill", "surface")
    both("button_secondary_background_fill_hover", "surface_2")
    both("button_secondary_text_color", "ink")
    both("button_secondary_border_color", "line_strong")
    both("button_secondary_border_color_hover", "ink")
    both("code_background_fill", "surface_2")
    both("accordion_text_color", "ink")
    both("table_border_color", "line")
    both("table_even_background_fill", "surface")
    both("table_odd_background_fill", "surface_2")
    both("color_accent", "accent")
    both("color_accent_soft", "surface_2")
    both("loader_color", "accent")

    # Gradio versions differ in which variables have a _dark twin; set only the ones this one knows.
    known = set(inspect.signature(gr.themes.Base.set).parameters)
    theme.set(
        **{k: v for k, v in values.items() if k in known},
        block_shadow="none",
        block_shadow_dark="none",
        button_primary_shadow="none",
        button_secondary_shadow="none",
        input_shadow="none",
        input_shadow_focus="none",
        block_border_width="1px",
        button_border_width="1px",
        block_title_text_weight="500",
        block_label_text_weight="500",
        button_large_text_weight="500",
        button_small_text_weight="500",
        prose_header_text_weight="700",
        layout_gap="16px",
    )
    return theme


HK_THEME = _theme()

# A few touches no theme variable reaches: tighter headings, mono for code,
# and the small caps labels used across the portfolio.
HK_CSS = """
.gradio-container { max-width: 1100px !important; }
.prose h1, .prose h2, .prose h3 { letter-spacing: -0.03em; }
.prose h1 { font-size: 28px; }
.prose code, .prose pre { font-family: var(--font-mono); }
.label-wrap span, .block-title, label > span { letter-spacing: 0.04em; }
footer { opacity: 0.6; }
"""
