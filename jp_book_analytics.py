# analytics.py
import csv
import re
from collections import Counter
from pathlib import Path
from flask import Flask, render_template_string

CSV = Path("本・漫画-Table 1.csv")
app = Flask(__name__)

# Matches 読了(2026) or 読了(2026年7月) — month optional
FINISHED_RE = re.compile(r"読了\((\d{4})(?:年(\d{1,2})月)?\)")
YEARS = [2025, 2026, 2027]
MONTHS = list(range(1, 13))
TRACKED = ("status", "type", "location")
TYPE_COL = "type"
MANGA_TYPES = ("manga", "漫画", "少女漫画", "少年漫画", "青年漫画")
BOOK_TYPES = ("book", "books", "本")


def load():
    with open(CSV, encoding="utf-8") as f:
        r = csv.reader(f, delimiter=";")
        headers = next(r)
        rows = [(x + [""] * len(headers))[: len(headers)] for x in r]
    return headers, rows


def analyze(headers, rows):
    stats = []
    for i, h in enumerate(headers):
        if h.strip().lower() not in TRACKED:
            continue
        col = [row[i].strip() for row in rows]
        non_empty = [v for v in col if v]
        stats.append({
            "name": h,
            "total": len(col),
            "filled": len(non_empty),
            "empty": len(col) - len(non_empty),
            "unique": len(set(non_empty)),
            "top": Counter(non_empty).most_common(5),
        })
    return stats


def row_finished(row):
    """Return set of (year, month_or_None) found anywhere in the row."""
    found = set()
    for cell in row:
        for m in FINISHED_RE.finditer(cell):
            year = int(m.group(1))
            month = int(m.group(2)) if m.group(2) else None
            found.add((year, month))
    return found


def classify_type(headers, row):
    try:
        type_i = next(i for i, h in enumerate(headers)
                      if h.strip().lower() == TYPE_COL)
    except StopIteration:
        return "unknown"
    t = row[type_i].strip().lower()
    if t in MANGA_TYPES:
        return "manga"
    if t in BOOK_TYPES:
        return "books"
    return "unknown"


def finished_by_month(rows):
    """Count (year, month) — rows with only a year go into a separate bucket."""
    counts = Counter()
    year_only = Counter()
    for row in rows:
        for (year, month) in row_finished(row):
            if month is None:
                year_only[year] += 1
            else:
                counts[(year, month)] += 1
    return (
        {year: [counts.get((year, month), 0) for month in MONTHS] for year in YEARS},
        {year: year_only.get(year, 0) for year in YEARS},
    )


def books_vs_manga(headers, rows):
    totals = {year: {"books": 0, "manga": 0, "unknown": 0} for year in YEARS}
    for row in rows:
        kind = classify_type(headers, row)
        seen_years = set()
        for (year, _month) in row_finished(row):
            if year in totals and year not in seen_years:
                totals[year][kind] += 1
                seen_years.add(year)
    return totals


TEMPLATE = """
<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>JP Books Analytics</title>
<style>
  body { font-family: system-ui, sans-serif; margin: 2rem; color: #222; }
  h1 { font-size: 1.4rem; }
  table { border-collapse: collapse; margin-bottom: 2rem; }
  th, td { border: 1px solid #ccc; padding: 4px 8px; font-size: 0.9rem; text-align: left; }
  th { background: #f4f4f4; }
  td.num { text-align: right; }
  .top { font-size: 0.8rem; color: #555; }
</style>
</head>
<body>

  <h2>Finished per month</h2>
  <table>
    <tr>
      <th>Year</th>
      {% for m in months %}<th>{{ m }}月</th>{% endfor %}
      <th>Undefined</th>
      <th>Total</th>
    </tr>
    {% for year in years %}
    <tr>
      <td>{{ year }}</td>
      {% for n in by_month[year] %}<td class="num">{{ n }}</td>{% endfor %}
      <td class="num">{{ year_only[year] }}</td>
      <td class="num"><b>{{ by_month[year]|sum + year_only[year] }}</b></td>
    </tr>
    {% endfor %}
  </table>

  <h2>Books vs manga per year</h2>
  <table>
    <tr><th>Year</th><th>Books</th><th>Manga</th><th>Total</th></tr>
    {% for year in years %}
    <tr>
      <td>{{ year }}</td>
      <td class="num">{{ bvm[year].books }}</td>
      <td class="num">{{ bvm[year].manga }}</td>
      <td class="num"><b>{{ bvm[year].books + bvm[year].manga + bvm[year].unknown }}</b></td>
    </tr>
    {% endfor %}
  </table>

  <h2>General stats</h2>
  <table>
    <tr><th>Column</th><th>Filled</th><th>Empty</th><th>Top values</th></tr>
    {% for s in stats %}
    <tr>
      <td>{{ s.name }}</td>
      <td>{{ s.filled }} / {{ s.total }}</td>
      <td>{{ s.empty }}</td>
      <td class="top">
        {% for v, n in s.top %}{{ v }} ({{ n }}){% if not loop.last %}, {% endif %}{% endfor %}
      </td>
    </tr>
    {% endfor %}
  </table>
</body>
</html>
"""


@app.route("/")
def index():
    headers, rows = load()
    stats = analyze(headers, rows)
    by_month, year_only = finished_by_month(rows)
    bvm = books_vs_manga(headers, rows)
    return render_template_string(
        TEMPLATE,
        headers=headers,
        rows=rows,
        stats=stats,
        by_month=by_month,
        year_only=year_only,
        bvm=bvm,
        years=YEARS,
        months=MONTHS,
    )


if __name__ == "__main__":
    app.run(debug=True)
