"""Draw the illustration used on each guide's card and page header.

Called by build.py. Each entry in _data/site.json names an icon with "art"
and a short label with "thumb"; the result goes to assets/img/thumb/<slug>.svg.
"""
import html

COLOURS = {  # background from, background to, accent
    "news": ("#3b0a1a", "#9f1239", "#fda4af"),
    "industry": ("#0c2340", "#1d5fa8", "#93c5fd"),
    "crypto": ("#22145c", "#6845e0", "#c4b5fd"),
    "saas": ("#06281f", "#0b7a55", "#6ee7b7"),
}

ICONS = {  # 24 x 24 line art
    "merge": '<circle cx="8.5" cy="12" r="6"/><circle cx="15.5" cy="12" r="6"/>',
    "gavel": '<path d="M13 4l7 7M10 7l7 7M12 5l-4.5 4.5M19 12l-4.5 4.5M11 11l-8 8 2 2 8-8M12 21h9"/>',
    "phone": '<rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M11 18.5h2M9 10.5l2.200 2.200L15 8.5"/>',
    "lock": '<rect x="4" y="10.5" width="16" height="11" rx="2"/><path d="M7.5 10.5V7a4.5 4.5 0 019 0v3.5M12 15v2.5"/>',
    "globe": '<circle cx="12" cy="12" r="9.5"/><path d="M2.5 12h19M12 2.5c4 3.5 4 15.5 0 19M12 2.5c-4 3.5-4 15.5 0 19"/>',
    "news": '<path d="M3 4h14v16H5a2 2 0 01-2-2zM17 9h4v9a2 2 0 01-4 0M6.5 8h7M6.5 12h7M6.5 16h4"/>',
    "scale": '<path d="M12 3v18M7 21h10M4 6.5h16M4 6.5L1.5 14h5zM20 6.5L17.5 14h5zM1.5 14a2.5 2.5 0 005 0M17.5 14a2.5 2.5 0 005 0"/>',
    "trend": '<path d="M2 18l6-7 5 4 8-10M15.5 5H21v5.5"/>',
    "chart": '<path d="M3 3v18h18M8 17v-5M13 17V7M18 17v-8"/>',
    "ticket": '<path d="M2 7h20v3.5a1.5 1.5 0 000 3V17H2v-3.5a1.5 1.5 0 000-3zM14 7v2M14 11v2M14 15v2"/>',
    "calendar": '<rect x="3" y="4.5" width="18" height="17" rx="2"/><path d="M3 10h18M8 2v5M16 2v5M7.5 14h2M14.5 14h2M7.5 18h2"/>',
    "wallet": '<path d="M3 6.5A2.5 2.5 0 015.5 4H18v4M3 6.5V18a2 2 0 002 2h16V8H5a2 2 0 01-2-1.5zM17 14h.01"/>',
    "blocks": '<rect x="2" y="8.5" width="6" height="6" rx="1"/><rect x="16" y="8.5" width="6" height="6" rx="1"/><rect x="9" y="8.5" width="6" height="6" rx="1"/><path d="M5 18h14M16.5 16l2.5 2-2.5 2"/>',
    "percent": '<path d="M19 5L5 19"/><circle cx="7" cy="7" r="3"/><circle cx="17" cy="17" r="3"/>',
    "users": '<circle cx="9" cy="8" r="4"/><path d="M1.5 21a7.5 7.5 0 0115 0M16 4.5a4 4 0 010 7M19 14.5a7 7 0 013.5 6.5"/>',
    "account": '<rect x="2" y="4" width="20" height="16" rx="2"/><circle cx="8.5" cy="10.5" r="2.5"/><path d="M4.5 17a4 4 0 018 0M15 9.5h4M15 13.5h4"/>',
    "coin": '<circle cx="12" cy="12" r="9.5"/><path d="M8 7.5h8M12 7.5v10M7.5 11.5c2.5 1.5 6.5 1.5 9 0"/>',
    "id": '<path d="M12 2.5l8 3v6c0 5-3.400 8.5-8 10-4.600-1.5-8-5-8-10v-6z"/><circle cx="12" cy="9.5" r="2.5"/><path d="M8 16a4 4 0 018 0"/>',
    "plug": '<path d="M9 2v5M15 2v5M6 7h12v4a6 6 0 01-12 0zM12 17v5"/>',
    "licence": '<path d="M5 2.5h10l4 4v9M5 2.5v19h6M8.5 8h5M8.5 12h7"/><circle cx="16.5" cy="17" r="3"/><path d="M15 19.5V23l1.5-1 1.5 1v-3.5"/>',
    "card": '<rect x="2" y="4.5" width="20" height="15" rx="2.5"/><path d="M2 9.5h20M6 15h4"/>',
    "key": '<circle cx="7.5" cy="15.5" r="5"/><path d="M11 12L21 2M17 6l3 3M14 9l2.5 2.5"/>',
    "layers": '<path d="M12 2.5l10 5-10 5-10-5zM2 12l10 5 10-5M2 16.5l10 5 10-5"/>',
    "shield": '<path d="M12 2.5l8 3v6c0 5-3.400 8.5-8 10-4.600-1.5-8-5-8-10v-6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
}


def draw(path, category, art, label):
    a, b, c = COLOURS[category]
    size = 62 if len(label) <= 7 else 50 if len(label) <= 9 else 42
    icon = ICONS[art]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 320" width="640" height="320">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
        f'<pattern id="d" width="26" height="26" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.6" fill="#fff" fill-opacity=".13"/></pattern></defs>'
        f'<rect width="640" height="320" fill="url(#g)"/><rect width="640" height="320" fill="url(#d)"/>'
        f'<circle cx="500" cy="160" r="128" fill="#fff" fill-opacity=".07"/><circle cx="500" cy="160" r="96" fill="#fff" fill-opacity=".08"/>'
        f'<g transform="translate(434 94) scale(5.5)" fill="none" stroke="#fff" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">{icon}</g>'
        f'<rect x="44" y="104" width="54" height="7" rx="3.5" fill="{c}"/>'
        f'<text x="42" y="{178 if size > 50 else 172}" fill="#fff" font-family="Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif" font-size="{size}" font-weight="800" letter-spacing="-1.5">{html.escape(label)}</text>'
        f'<path d="M44 222h150M44 240h96" stroke="{c}" stroke-opacity=".55" stroke-width="7" stroke-linecap="round"/></svg>\n',
        encoding="utf-8", newline="\n")
