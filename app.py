"""Simplified Home Lab Dashboard.

Resources are loaded from a CSV file next to this script (or from the path
given by the DASHBOARD_DATA_FILE environment variable) and rendered with
Bootstrap.
"""

import csv
import logging
import os
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, redirect, render_template, url_for

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = Path(os.environ.get("DASHBOARD_DATA_FILE", BASE_DIR / "data.csv")).expanduser()
if not DATA_FILE.is_absolute():
    DATA_FILE = (BASE_DIR / DATA_FILE).resolve()

logger = logging.getLogger(__name__)

# Prevent a crafted CSV entry from turning a dashboard link into script execution.
ALLOWED_URL_SCHEMES = {"http", "https"}
LOCAL_ICON_PREFIX = "/static/icons/"


def safe_link(url):
    """Return the URL only when it uses a scheme that is safe to link to."""
    if not url:
        return ""
    if urlparse(url).scheme.lower() in ALLOWED_URL_SCHEMES:
        return url
    logger.warning("Ignoring unsupported link scheme in data file: %s", url)
    return ""


def safe_icon(value):
    """Return a safe icon reference.

    Allows http(s) URLs and local icon files shipped in static/icons/.
    Bare filenames (for example "grafana.png") are resolved to /static/icons/.
    """
    if not value:
        return ""
    if urlparse(value).scheme.lower() in ALLOWED_URL_SCHEMES:
        return value

    # Allow local static icon paths or bare filenames for offline use.
    if value.startswith(LOCAL_ICON_PREFIX):
        filename = value[len(LOCAL_ICON_PREFIX):]
    elif "/" not in value and "\\" not in value:
        filename = value
    else:
        logger.warning("Ignoring unsupported icon path in data file: %s", value)
        return ""

    if not filename or filename in {".", ".."}:
        logger.warning("Ignoring unsupported icon path in data file: %s", value)
        return ""
    if Path(filename).name != filename:
        logger.warning("Ignoring unsupported icon path in data file: %s", value)
        return ""
    if not re.fullmatch(r"[A-Za-z0-9._-]+\.(?:png|svg|webp|jpg|jpeg|gif)", filename):
        logger.warning("Ignoring unsupported icon path in data file: %s", value)
        return ""

    icon_path = BASE_DIR / "static" / "icons" / filename
    if not icon_path.is_file():
        logger.warning("Icon file not found: %s", icon_path)
    return LOCAL_ICON_PREFIX + filename


COLUMN_NAMES = {
    "name": ("resource name", "name"),
    "link1": ("link 1", "link1"),
    "link2": ("link 2", "link2"),
    "link3": ("link 3", "link3"),
    "icon": ("icon url", "icon link", "icon", "logo url", "logo"),
}


def column_indexes(header):
    """Map CSV columns by header name, falling back to the original layout."""
    normalized = [cell.strip().lower() for cell in header]
    indexes = {}
    for key, aliases in COLUMN_NAMES.items():
        indexes[key] = next(
            (normalized.index(alias) for alias in aliases if alias in normalized), None
        )

    # Legacy files have four columns with no header labels to look up.
    for key, default in (("name", 0), ("link1", 1), ("link2", 2), ("link3", 3)):
        if indexes[key] is None:
            indexes[key] = default
    if indexes["icon"] is None and len(header) >= 5:
        indexes["icon"] = 4  # Optional fifth column.

    return indexes


def load_data(path=None):
    """Read resources from the CSV file.

    Missing files, empty files and incomplete rows are handled gracefully so
    that one bad entry cannot take down the whole dashboard. The optional
    fifth column (or a column named "Icon URL") supplies a service icon.
    """
    csv_path = Path(path) if path is not None else DATA_FILE
    resources = []

    try:
        with csv_path.open(newline="", encoding="utf-8-sig") as csvfile:
            reader = csv.reader(csvfile)
            header = next(reader, None)  # An empty file is not an error.
            if header is None:
                return resources

            indexes = column_indexes(header)

            def cell(row, key):
                index = indexes.get(key)
                return row[index].strip() if index is not None and index < len(row) else ""

            for row_number, row in enumerate(reader, start=2):
                if not row or not any(entry.strip() for entry in row):
                    continue  # Ignore blank lines.

                name = cell(row, "name")
                if not name:
                    logger.warning("Skipping row %d: missing resource name", row_number)
                    continue

                resources.append(
                    {
                        "name": name,
                        "link1": safe_link(cell(row, "link1")),
                        "link2": safe_link(cell(row, "link2")),
                        "link3": safe_link(cell(row, "link3")),
                        "icon": safe_icon(cell(row, "icon")),
                    }
                )
    except FileNotFoundError:
        logger.error("Data file not found: %s", csv_path)
    except (OSError, UnicodeError, csv.Error) as exc:
        logger.error("Could not read data file %s: %s", csv_path, exc)

    return resources


@app.route("/")
def index():
    return redirect(url_for("dashboard"))


@app.route("/classic")
def classic():
    return render_template("index.html", resources=load_data())


@app.route("/dashboard")
def dashboard():
    resources = load_data()
    try:
        updated_at = datetime.fromtimestamp(DATA_FILE.stat().st_mtime).strftime("%d %b %Y, %H:%M")
    except OSError:
        updated_at = "unavailable"
    total_links = sum(
        1
        for resource in resources
        for key in ("link1", "link2", "link3")
        if resource[key]
    )
    return render_template(
        "dashboard.html",
        resources=resources,
        updated_at=updated_at,
        total_links=total_links,
    )


if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "").strip().lower() in {"1", "true", "yes", "on"}
    host = os.environ.get("FLASK_HOST", "0.0.0.0")
    port = int(os.environ.get("FLASK_PORT", "5000"))
    app.run(host=host, port=port, debug=debug)
