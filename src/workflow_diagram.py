"""Draw the review workflow as an SVG, filled in with the latest results."""
from html import escape

BLUE, ORANGE, GREEN = "#1b64be", "#b8480f", "#006c10"
CARD_W, CARD_H, GAP, LEFT = 352, 214, 40, 32
SQL_CHECKS = {"duplicate_rows", "unit_error", "missing_quarters", "arithmetic", "scenario_order"}


def ids(values):
    return ", ".join(sorted(set(values))) or "None"


def tally(calls):
    return " · ".join(f"{(calls == c).sum()} {c}" for c in ["Accept", "Adjust", "Reject"])


def text(x, y, value, size=17, color="#191919", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}">{escape(str(value))}</text>')


def card(col, y, number, color, title, lines, label, result):
    x = LEFT + col * (CARD_W + GAP)
    parts = [
        f'<rect x="{x}" y="{y}" width="{CARD_W}" height="{CARD_H}" rx="10" fill="#ffffff" stroke="#c2c2c2"/>',
        f'<circle cx="{x + 34}" cy="{y + 36}" r="16" fill="{color}"/>',
        f'<text x="{x + 34}" y="{y + 42}" font-size="17" font-weight="700" fill="#ffffff" text-anchor="middle">{number}</text>',
        text(x + 62, y + 43, title, 21, weight=700),
    ]
    parts += [text(x + 20, y + 80 + i * 25, line, color="#444444") for i, line in enumerate(lines)]
    parts += [
        f'<line x1="{x + 20}" y1="{y + 138}" x2="{x + CARD_W - 20}" y2="{y + 138}" stroke="#e7e7e7"/>',
        text(x + 20, y + 164, label, 15, "#666666"),
        text(x + 20, y + 191, result, 16.5, color, 700),
    ]
    return "\n".join(parts)


def draw(findings, calls, key, path):
    sql = findings.check_name.isin(SQL_CHECKS)
    changed = calls[calls.suggested_call != calls.final_call].company_id
    flagged = set(findings.company_id)
    late = key[~key.company_id.isin(flagged | set(changed))].company_id

    top, bottom = 142, 460
    cards = [
        card(0, top, 1, BLUE, "Check the data", ["SQL looks for duplicates, wrong units,", "bad totals and scenarios out of order"],
             "Flagged", ids(findings[sql].company_id)),
        card(1, top, 2, BLUE, "Test the assumptions", ["Python compares growth, seasonality,", "margin and range with past results"],
             "Flagged", ids(findings[~sql].company_id)),
        card(2, top, 3, BLUE, "Suggest a call", ["High severity: Reject. Medium: Adjust.", "No findings: Accept"],
             "Suggested calls", tally(calls.suggested_call)),
        card(0, bottom, 4, ORANGE, "Human review", ["A person reads the rationale and", "confirms or overrides every call"],
             "Overridden", ids(changed)),
        card(1, bottom, 5, ORANGE, "Final call", ["Each decision is recorded", "with a written reason"],
             "Final calls", tally(calls.final_call)),
        card(2, bottom, 6, GREEN, "Backtest", ["Forecasts meet the 2025 actuals,", "which no earlier step has seen"],
             "Flaw seen only here", ids(late)),
    ]
    arrow = 'stroke="#666666" stroke-width="2" fill="none" marker-end="url(#a)"'
    x = [LEFT + i * (CARD_W + GAP) for i in range(3)]
    links = [f'<path d="M{x[i] + CARD_W + 4} {y + CARD_H / 2} H{x[i + 1] - 5}" {arrow}/>'
             for y in (top, bottom) for i in (0, 1)]
    mid = x[0] + CARD_W / 2
    links.append(f'<path d="M{x[2] + CARD_W / 2} {top + CARD_H + 2} V{top + CARD_H + 26} H{mid} V{bottom - 5}" {arrow}/>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 706" role="img" font-family="Segoe UI, Helvetica, Arial, sans-serif">
<title>Forecast review workflow: check data, test assumptions, suggest a call, human review, final call, backtest</title>
<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="#666666"/></marker></defs>
<rect width="1200" height="706" rx="12" fill="#f9f9f9"/>
{text(LEFT, 50, "Rules find the errors. A person makes the call.", 28, weight=700)}
{text(LEFT, 80, f"{len(calls)} synthetic forecasts, {len(key)} with a planted flaw", 18, "#666666")}
{text(LEFT, 124, "Automated rules", 17, BLUE, 700)}
{text(x[0], bottom - 14, "Human judgement", 17, ORANGE, 700)}
{text(x[2], bottom - 14, "Reality check", 17, GREEN, 700)}
{chr(10).join(cards)}
{chr(10).join(links)}
</svg>
"""
    path.write_text(svg, encoding="utf-8")
