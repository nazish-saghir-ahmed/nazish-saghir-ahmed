"""Render animated Code Pet SVG widgets from GitHub profile data."""

from __future__ import annotations

import html
import textwrap
from typing import Any

FONT_MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"
FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', sans-serif"
FONT_SERIF = "Georgia, 'Times New Roman', serif"


def _esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def _fmt_num(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M".replace(".0M", "M")
    if n >= 10_000:
        return f"{n / 1_000:.0f}K"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K".replace(".0K", "K")
    return str(n)


def _wrap_lines(text: str, width: int, max_lines: int) -> list[str]:
    clean = " ".join((text or "").split())
    if not clean:
        return []
    lines = textwrap.wrap(clean, width=width)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        if len(lines[-1]) > 3:
            lines[-1] = lines[-1][:-1].rstrip() + "…"
    return lines


def _habitat_defs(grad_id: str = "habitat") -> str:
    return f"""
    <radialGradient id="{grad_id}" cx="50%" cy="42%" r="70%">
      <stop offset="0%" stop-color="#2b080b"/>
      <stop offset="55%" stop-color="#140507"/>
      <stop offset="100%" stop-color="#0A0A0A"/>
    </radialGradient>"""


def _fireflies_svg(count: int = 12, width: int = 880, height: int = 330) -> str:
    coords = [
        (74, 82, 2.2, "#E5EE4E", 6.2, -1.1),
        (158, 224, 1.8, "#ECBDD8", 7.4, -3.2),
        (232, 108, 2.6, "#E5EE4E", 5.8, -0.6),
        (312, 274, 1.7, "#ECBDD8", 8.1, -4.5),
        (560, 96, 2.4, "#ECBDD8", 6.5, -2.0),
        (648, 246, 2.0, "#E5EE4E", 7.0, -5.1),
        (724, 128, 2.8, "#E5EE4E", 5.4, -1.7),
        (798, 210, 1.9, "#ECBDD8", 8.6, -3.8),
        (118, 286, 2.1, "#E5EE4E", 6.8, -2.7),
        (430, 58, 1.6, "#ECBDD8", 7.8, -4.0),
        (690, 68, 2.2, "#ECBDD8", 6.0, -0.9),
        (830, 112, 1.8, "#E5EE4E", 7.2, -5.5),
    ]
    out = []
    for x, y, r, color, dur, delay in coords[:count]:
        sx = int(x * width / 880)
        sy = int(y * height / 330)
        out.append(
            f'<circle class="fly" cx="{sx}" cy="{sy}" r="{r}" fill="{color}" '
            f'style="animation-duration:{dur}s;animation-delay:{delay}s"/>'
        )
    return "\n  ".join(out)


def _pet_stage_and_state(data: dict[str, Any]) -> tuple[str, str, float]:
    total = data.get("total_contributions", 0)
    weekly = data.get("weekly_streak", 0)
    quiet = data.get("quiet_weeks", 0)

    if total < 50:
        stage, scale = "egg", 0.78
    elif total < 300:
        stage, scale = "baby", 0.86
    elif total < 1000:
        stage, scale = "teen", 0.95
    else:
        stage, scale = "adult", 1.04

    if quiet >= 2:
        state = "sleeping"
    elif weekly >= 52:
        state = "vivid"
    else:
        state = "active"
    return stage, state, scale


def render_pet_device(data: dict[str, Any]) -> str:
    login = _esc(data["login"]).upper()
    total = data.get("total_contributions", 0)
    weekly = data.get("weekly_streak", 0)
    meter = min(weekly, 13)
    stage, state, scale = _pet_stage_and_state(data)

    langs = data.get("languages") or [{"name": "Code", "color": "#3178c6", "percent": 100}]
    c1 = langs[0]["color"]
    c2 = langs[1]["color"] if len(langs) > 1 else "#22d3ee"
    c3 = langs[2]["color"] if len(langs) > 2 else "#4ade80"

    if state == "vivid":
        pill_bg, pill_fg, pill_text = "#E5EE4E", "#0A0A0A", f"WEEK {weekly} · VIVID"
        caption = "A full year of weeks: vivid."
    elif state == "sleeping":
        pill_bg, pill_fg, pill_text = "#27272a", "#d4d4d8", "QUIET · SLEEPING"
        caption = "Resting until the next commit."
    else:
        pill_bg, pill_fg, pill_text = "#A21517", "#FFFFFF", f"WEEK {weekly} · ACTIVE"
        caption = f"{meter}/13 weeks toward full meter."

    # Halo & stars for vivid state
    halo_svg = ""
    if state == "vivid":
        halo_svg = """
    <g transform="translate(440 188)">
      <circle class="spin" r="118" fill="none" stroke="url(#aura)" stroke-width="3" stroke-dasharray="18 10" opacity="0.85"/>
    </g>"""

    stars_coords = [(285, 110, 0.0), (595, 118, 0.4), (315, 255, 0.8), (570, 250, 1.2), (440, 62, 1.6)]
    stars_svg = "\n    ".join(
        f'<path class="twinkle" style="animation-delay:{d}s" fill="#fde68a" '
        f'd="M{x} {y-8} L{x+2.2} {y-2.2} L{x+8} {y} L{x+2.2} {y+2.2} L{x} {y+8} L{x-2.2} {y+2.2} L{x-8} {y} L{x-2.2} {y-2.2} Z"/>'
        for x, y, d in stars_coords
    ) if state != "sleeping" else ""

    # Eyes & mouth depending on sleeping vs awake
    if state == "sleeping":
        eyes_svg = """
        <path d="M-24 -6 Q-17 0 -10 -6" fill="none" stroke="#0f172a" stroke-width="3.2" stroke-linecap="round"/>
        <path d="M10 -6 Q17 0 24 -6" fill="none" stroke="#0f172a" stroke-width="3.2" stroke-linecap="round"/>
        <circle cx="0" cy="8" r="3.5" fill="#0f172a" opacity="0.75"/>
        <text class="zzz" x="48" y="-36" font-family="ui-monospace, monospace" font-size="16" font-weight="700" fill="#a7f3d0">z</text>
        <text class="zzz" x="62" y="-54" font-family="ui-monospace, monospace" font-size="20" font-weight="700" fill="#fde68a" style="animation-delay:0.8s">Z</text>"""
        creature_cls = "sleep"
    else:
        eyes_svg = """
        <g class="blink">
          <ellipse cx="-17" cy="-6" rx="6.5" ry="8" fill="#0f172a"/>
          <ellipse cx="17" cy="-6" rx="6.5" ry="8" fill="#0f172a"/>
          <circle cx="-15" cy="-9" r="2.3" fill="#ffffff"/>
          <circle cx="19" cy="-9" r="2.3" fill="#ffffff"/>
        </g>
        <path d="M-8 8 Q0 15 8 8" fill="none" stroke="#0f172a" stroke-width="3" stroke-linecap="round"/>"""
        creature_cls = "hop"

    # Language pills at bottom of scene
    shown_langs = langs[:4]
    pill_w = 112
    gap = 10
    total_w = len(shown_langs) * pill_w + max(0, len(shown_langs) - 1) * gap
    start_x = (880 - total_w) / 2
    lang_pills = []
    for idx, lg in enumerate(shown_langs):
        px = start_x + idx * (pill_w + gap)
        lname = _esc(lg["name"])[:11]
        lcol = _esc(lg["color"])
        lang_pills.append(
            f'<g transform="translate({px:.1f} 308)">'
            f'<rect width="{pill_w}" height="26" rx="13" fill="#061219" fill-opacity="0.78" stroke="{lcol}" stroke-opacity="0.75" stroke-width="1.2"/>'
            f'<circle cx="15" cy="13" r="4.5" fill="{lcol}"/>'
            f'<text x="26" y="17" font-family="{FONT_MONO}" font-size="11" fill="#e2e8f0">{lname}</text>'
            f'</g>'
        )

    # 13-week streak meter
    segs = []
    for i in range(13):
        sx = 508 + i * 26
        filled = i < meter
        fill = _esc(c1) if filled else "#1e293b"
        op = "1" if filled else "0.55"
        segs.append(f'<rect x="{sx}" y="418" width="20" height="14" rx="4" fill="{fill}" opacity="{op}"/>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 480" width="100%" role="img" aria-label="{login} Code Pet">
  <defs>
    {_habitat_defs("habitat")}
    <linearGradient id="aura" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#f472b6"/>
      <stop offset="33%" stop-color="#facc15"/>
      <stop offset="66%" stop-color="#4ade80"/>
      <stop offset="100%" stop-color="#22d3ee"/>
    </linearGradient>
    <radialGradient id="pet-body" cx="38%" cy="32%" r="72%">
      <stop offset="0%" stop-color="#e2e8f0"/>
      <stop offset="35%" stop-color="{_esc(c1)}"/>
      <stop offset="100%" stop-color="{_esc(c2)}"/>
    </radialGradient>
    <clipPath id="scene-clip">
      <rect x="20" y="20" width="840" height="330" rx="22"/>
    </clipPath>
    <style>
      @keyframes floatFly {{
        0%, 100% {{ transform: translate(0px, 0px); opacity: 0.25; }}
        50% {{ transform: translate(8px, -14px); opacity: 0.95; }}
      }}
      @keyframes hopAnim {{
        0%, 100% {{ transform: translateY(0px) scale(1, 1); }}
        45% {{ transform: translateY(-10px) scale(0.98, 1.03); }}
      }}
      @keyframes sleepAnim {{
        0%, 100% {{ transform: translateY(4px) scale(1.02, 0.97); }}
        50% {{ transform: translateY(6px) scale(1.04, 0.95); }}
      }}
      @keyframes shadowPulse {{
        0%, 100% {{ transform: scaleX(1); opacity: 0.35; }}
        45% {{ transform: scaleX(0.84); opacity: 0.22; }}
      }}
      @keyframes blinkAnim {{
        0%, 92%, 100% {{ transform: scaleY(1); }}
        96% {{ transform: scaleY(0.08); }}
      }}
      @keyframes spinSlow {{
        from {{ transform: rotate(0deg); }}
        to {{ transform: rotate(360deg); }}
      }}
      @keyframes twinkleAnim {{
        0%, 100% {{ opacity: 0.25; transform: scale(0.75); }}
        50% {{ opacity: 1; transform: scale(1.15); }}
      }}
      @keyframes zzzFloat {{
        0% {{ opacity: 0; transform: translate(0, 6px); }}
        40% {{ opacity: 0.9; }}
        100% {{ opacity: 0; transform: translate(10px, -18px); }}
      }}
      .fly {{ animation: floatFly 6.5s ease-in-out infinite; }}
      .hop {{ animation: hopAnim 2.6s ease-in-out infinite; }}
      .sleep {{ animation: sleepAnim 3.8s ease-in-out infinite; }}
      .shadow {{ animation: shadowPulse 2.6s ease-in-out infinite; transform-origin: center; }}
      .blink {{ animation: blinkAnim 4.5s ease-in-out infinite; transform-origin: 0px -6px; }}
      .spin {{ animation: spinSlow 24s linear infinite; }}
      .twinkle {{ animation: twinkleAnim 2.4s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }}
      .zzz {{ animation: zzzFloat 2.6s ease-in-out infinite; }}
    </style>
  </defs>

  <!-- Outer Device Frame -->
  <rect width="880" height="480" rx="28" fill="#0A0A0A" stroke="#A21517" stroke-opacity="0.7" stroke-width="1.5"/>

  <!-- Habitat Scene -->
  <g clip-path="url(#scene-clip)">
    <rect x="20" y="20" width="840" height="330" rx="22" fill="url(#habitat)"/>
    {_fireflies_svg(12, 880, 330)}
    {halo_svg}
    {stars_svg}

    <!-- Top Header Inside Scene -->
    <text x="44" y="54" font-family="{FONT_MONO}" font-size="12" font-weight="600" letter-spacing="1.6" fill="#E5EE4E">CODE PET · @{login}</text>
    <g transform="translate(674 36)">
      <rect width="162" height="26" rx="13" fill="{pill_bg}"/>
      <text x="81" y="17" text-anchor="middle" font-family="{FONT_MONO}" font-size="11" font-weight="700" letter-spacing="0.8" fill="{pill_fg}">{pill_text}</text>
    </g>

    <!-- Creature -->
    <g transform="translate(440 198) scale({scale})">
      <ellipse class="shadow" cx="0" cy="64" rx="48" ry="10" fill="#020617"/>
      <g class="{creature_cls}">
        <!-- Tail -->
        <path d="M40 24 Q70 16 66 -8 Q62 -20 50 -14" fill="none" stroke="{_esc(c1)}" stroke-width="11" stroke-linecap="round"/>
        <!-- Ears -->
        <path d="M-40 -26 L-52 -66 L-14 -44 Z" fill="{_esc(c1)}"/>
        <path d="M40 -26 L52 -66 L14 -44 Z" fill="{_esc(c1)}"/>
        <path d="M-36 -30 L-44 -56 L-20 -42 Z" fill="{_esc(c2)}" opacity="0.85"/>
        <path d="M36 -30 L44 -56 L20 -42 Z" fill="{_esc(c2)}" opacity="0.85"/>
        <!-- Antenna -->
        <path d="M0 -46 Q4 -68 16 -74" fill="none" stroke="#94a3b8" stroke-width="3" stroke-linecap="round"/>
        <circle cx="18" cy="-75" r="6" fill="{_esc(c3)}"/>
        <!-- Body -->
        <ellipse cx="0" cy="4" rx="52" ry="48" fill="url(#pet-body)"/>
        <!-- Freckles / Spots -->
        <circle cx="-30" cy="20" r="5" fill="{_esc(c3)}" opacity="0.65"/>
        <circle cx="32" cy="16" r="4" fill="{_esc(c3)}" opacity="0.65"/>
        <!-- Cheeks -->
        <ellipse cx="-29" cy="4" rx="8" ry="4.5" fill="#ff7aa8" opacity="0.5"/>
        <ellipse cx="29" cy="4" rx="8" ry="4.5" fill="#ff7aa8" opacity="0.5"/>
        <!-- Face -->
        {eyes_svg}
        <!-- Feet -->
        <ellipse cx="-22" cy="50" rx="14" ry="8" fill="#0f172a" opacity="0.75"/>
        <ellipse cx="22" cy="50" rx="14" ry="8" fill="#0f172a" opacity="0.75"/>
      </g>
    </g>

    <!-- Language Pills -->
    {"".join(lang_pills)}
  </g>

  <!-- Footer Stats -->
  <text x="36" y="410" font-family="{FONT_SERIF}" font-style="italic" font-size="32" font-weight="700" fill="#f8fafc">{total:,}</text>
  <text x="{48 + len(f'{total:,}') * 17}" y="408" font-family="{FONT_SANS}" font-size="14" fill="#cbd5e1">contributions this year · {stage}</text>
  <text x="36" y="436" font-family="{FONT_SANS}" font-size="13" fill="#94a3b8">{_esc(caption)}</text>

  <text x="508" y="404" font-family="{FONT_MONO}" font-size="11" letter-spacing="1.4" fill="#94a3b8">STREAK {meter}/13 WEEKS</text>
  {"".join(segs)}
  <text x="844" y="458" text-anchor="end" font-family="{FONT_MONO}" font-size="10" fill="#475569">self-hosted · github actions</text>
</svg>
"""


def render_pet_about(data: dict[str, Any]) -> str:
    name = _esc(data.get("name") or data["login"])
    bio_raw = data.get("bio") or "Building software in public."
    if data.get("status"):
        bio_raw = f"{bio_raw} — {data['status']}"
    bio_lines = _wrap_lines(bio_raw, 66, 2)

    meta_parts = []
    if data.get("location"):
        meta_parts.append(_esc(data["location"]))
    if data.get("company"):
        meta_parts.append(_esc(data["company"]))
    meta_parts.append(f"{data.get('followers', 0):,} followers")
    meta_parts.append(f"{data.get('repo_count', 0):,} repositories")
    meta_line = " · ".join(meta_parts)

    avatar_b64 = data.get("avatar_b64") or ""
    if avatar_b64:
        avatar_el = f'<image href="{avatar_b64}" x="716" y="53" width="124" height="124" clip-path="url(#av-clip)" preserveAspectRatio="xMidYMid slice"/>'
    else:
        avatar_el = f'<circle cx="778" cy="115" r="62" fill="#1e293b"/><text x="778" y="124" text-anchor="middle" font-family="{FONT_SANS}" font-size="28" fill="#a7f3d0">{_esc(data["login"][:2].upper())}</text>'

    bio_svg = "\n  ".join(
        f'<text x="36" y="{118 + idx * 24}" font-family="{FONT_SANS}" font-size="15" fill="#cbd5e1">{_esc(line)}</text>'
        for idx, line in enumerate(bio_lines)
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 230" width="100%" role="img" aria-label="About {name}">
  <defs>
    {_habitat_defs("about-bg")}
    <clipPath id="av-clip">
      <circle cx="778" cy="115" r="62"/>
    </clipPath>
  </defs>
  <rect width="880" height="230" rx="22" fill="url(#about-bg)" stroke="#1e293b" stroke-width="1.2"/>
  <text x="36" y="44" font-family="{FONT_MONO}" font-size="11" font-weight="600" letter-spacing="1.8" fill="#a7f3d0">PET OWNER</text>
  <text x="36" y="84" font-family="{FONT_SANS}" font-size="30" font-weight="700" fill="#f8fafc">{name}</text>
  {bio_svg}
  <text x="36" y="190" font-family="{FONT_MONO}" font-size="12" fill="#94a3b8">{meta_line}</text>
  <circle cx="778" cy="115" r="64" fill="none" stroke="#2dd4bf" stroke-opacity="0.45" stroke-width="2"/>
  {avatar_el}
</svg>
"""


def render_pet_card(repo: dict[str, Any], index: int) -> str:
    toy_num = f"TOY 0{index + 1}"
    name = _esc(repo["name"])[:24]
    desc_lines = _wrap_lines(repo.get("description") or "No description provided.", 38, 2)
    lang = _esc(repo.get("language") or "Code")
    lcol = _esc(repo.get("language_color") or "#60a5fa")
    stars = _fmt_num(repo.get("stars", 0))
    forks = _fmt_num(repo.get("forks", 0))

    desc_svg = "\n  ".join(
        f'<text x="24" y="{100 + idx * 20}" font-family="{FONT_SANS}" font-size="13" fill="#94a3b8">{_esc(line)}</text>'
        for idx, line in enumerate(desc_lines)
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 430 204" width="100%" role="img" aria-label="{name}">
  <defs>
    {_habitat_defs(f"card-bg-{index}")}
  </defs>
  <rect width="430" height="204" rx="18" fill="url(#card-bg-{index})" stroke="#1e293b" stroke-width="1.2"/>
  <text x="24" y="34" font-family="{FONT_MONO}" font-size="11" font-weight="600" letter-spacing="1.6" fill="#a7f3d0">{toy_num}</text>
  <text x="24" y="68" font-family="{FONT_SANS}" font-size="22" font-weight="700" fill="#f8fafc">{name}</text>
  {desc_svg}

  <!-- Decorative Mini Code Badge -->
  <g transform="translate(328 24)">
    <rect width="78" height="44" rx="10" fill="#061219" fill-opacity="0.7" stroke="{lcol}" stroke-opacity="0.45"/>
    <rect x="12" y="12" width="34" height="5" rx="2.5" fill="{lcol}" opacity="0.85"/>
    <rect x="12" y="22" width="52" height="5" rx="2.5" fill="#475569" opacity="0.7"/>
    <rect x="12" y="31" width="24" height="5" rx="2.5" fill="#a7f3d0" opacity="0.6"/>
  </g>

  <!-- Footer Metadata -->
  <circle cx="30" cy="172" r="5" fill="{lcol}"/>
  <text x="42" y="176" font-family="{FONT_MONO}" font-size="12" fill="#e2e8f0">{lang}</text>
  <text x="406" y="176" text-anchor="end" font-family="{FONT_MONO}" font-size="12" fill="#cbd5e1">★ {stars}   ⑂ {forks}</text>
</svg>
"""


def render_pet_stack(data: dict[str, Any]) -> str:
    langs = data.get("languages") or [{"name": "Code", "color": "#3178c6", "percent": 100}]
    rows = []
    for idx, lg in enumerate(langs[:5]):
        y = 74 + idx * 40
        pct = max(1, min(100, int(lg["percent"])))
        bar_w = max(8, round(540 * pct / 100))
        lcol = _esc(lg["color"])
        lname = _esc(lg["name"])
        delay = idx * 0.1
        rows.append(
            f'<g transform="translate(36 {y})">'
            f'<circle cx="8" cy="8" r="5.5" fill="{lcol}"/>'
            f'<text x="24" y="13" font-family="{FONT_SANS}" font-size="14" font-weight="600" fill="#f1f5f9">{lname}</text>'
            f'<rect x="180" y="0" width="540" height="16" rx="8" fill="#94a3b8" fill-opacity="0.16"/>'
            f'<rect class="grow" x="180" y="0" width="{bar_w}" height="16" rx="8" fill="{lcol}" style="animation-delay:{delay:.1f}s"/>'
            f'<text x="808" y="13" text-anchor="end" font-family="{FONT_MONO}" font-size="13" fill="#cbd5e1">{pct}%</text>'
            f'</g>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 288" width="100%" role="img" aria-label="Top Languages">
  <defs>
    {_habitat_defs("stack-bg")}
    <style>
      @keyframes growBar {{
        from {{ transform: scaleX(0); }}
        to {{ transform: scaleX(1); }}
      }}
      .grow {{
        transform-box: fill-box;
        transform-origin: left center;
        animation: growBar 0.9s cubic-bezier(0.22, 1, 0.36, 1) both;
      }}
    </style>
  </defs>
  <rect width="880" height="288" rx="22" fill="url(#stack-bg)" stroke="#1e293b" stroke-width="1.2"/>
  <text x="36" y="44" font-family="{FONT_MONO}" font-size="11" font-weight="600" letter-spacing="1.8" fill="#a7f3d0">WHAT IT EATS</text>
  {"".join(rows)}
</svg>
"""


def render_pet_log(data: dict[str, Any]) -> str:
    weeks = data.get("last_26_weeks", [])
    max_cnt = max(
        (d.get("contributionCount", 0) for w in weeks for d in w.get("contributionDays", [])),
        default=1,
    ) or 1

    cells = []
    for w_idx, w in enumerate(weeks[-26:]):
        days = w.get("contributionDays", [])
        for d_idx, d in enumerate(days[:7]):
            cnt = d.get("contributionCount", 0)
            if cnt == 0:
                fill, op = "#94a3b8", "0.10"
            else:
                ratio = cnt / max_cnt
                op = "1"
                if ratio < 0.25:
                    fill = "#5c0d10"
                elif ratio < 0.5:
                    fill = "#A21517"
                elif ratio < 0.75:
                    fill = "#e11d48"
                else:
                    fill = "#E5EE4E"
            cx = 36 + w_idx * 18
            cy = 74 + d_idx * 18
            cells.append(
                f'<rect x="{cx}" y="{cy}" width="13" height="13" rx="3" fill="{fill}" fill-opacity="{op}"/>'
            )

    cur = data.get("current_streak", 0)
    best = data.get("best_streak", 0)
    total = data.get("total_contributions", 0)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 264" width="100%" role="img" aria-label="Contribution Care Log">
  <defs>
    {_habitat_defs("log-bg")}
  </defs>
  <rect width="880" height="264" rx="22" fill="url(#log-bg)" stroke="#A21517" stroke-opacity="0.65" stroke-width="1.2"/>
  <text x="36" y="44" font-family="{FONT_MONO}" font-size="11" font-weight="600" letter-spacing="1.8" fill="#E5EE4E">CARE LOG · 26 WEEKS</text>

  <!-- 26x7 Heatmap -->
  {"".join(cells)}

  <!-- Streak Stats -->
  <g transform="translate(560 72)">
    <text x="0" y="14" font-family="{FONT_MONO}" font-size="11" letter-spacing="1.5" fill="#94a3b8">FED IN A ROW</text>
    <text x="0" y="42" font-family="{FONT_SANS}" font-size="24" font-weight="700" fill="#f8fafc">{cur} days</text>

    <text x="0" y="76" font-family="{FONT_MONO}" font-size="11" letter-spacing="1.5" fill="#94a3b8">BEST STREAK</text>
    <text x="0" y="104" font-family="{FONT_SANS}" font-size="24" font-weight="700" fill="#f8fafc">{best} days</text>

    <text x="0" y="138" font-family="{FONT_MONO}" font-size="11" letter-spacing="1.5" fill="#94a3b8">MEALS THIS YEAR</text>
    <text x="0" y="166" font-family="{FONT_SANS}" font-size="24" font-weight="700" fill="#E5EE4E">{total:,}</text>
  </g>
</svg>
"""
