# Simplified Home Lab Dashboard

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)

A small Flask app that turns a CSV of service links into a personal home-lab start page. There is no database and no frontend build step: Bootstrap is bundled locally, and the page is rebuilt from `data.csv` on every request.

## Highlights

- **Two views from one data source** — a modern card dashboard and the original table view.
- **Searchable and sortable** — filter services by name or URL; sort by name or number of links.
- **Light/dark theme** — remembered in the browser; respects your system preference on first visit.
- **Offline-ready icons** — ships the full Homarr dashboard-icons PNG set in `static/icons/` for local use, with built-in SVG fallback.
- **Safe by default** — debug mode is off, the Docker image runs as a non-root user, and only `http://` / `https://` links are rendered.
- **Flexible deployment** — run directly with Python, in a virtual environment, or with Docker Compose (local build or pre-built image).

## Views

| View | URL | Description |
| --- | --- | --- |
| Modern dashboard | `http://localhost:5000/dashboard` | Responsive service cards with icons, search, sorting, theme toggle and refresh. Press `/` to focus the search box. |
| Classic table | `http://localhost:5000/classic` | The original compact table of resource names and links. |

`http://localhost:5000/` redirects to the modern dashboard. Both views read the same `data.csv`. Changes to the file appear on the next page load — no restart required.

## Quick start

Requires Python 3.9 or newer.

```bash
git clone https://github.com/rajeshprasanth/simplified-dashboard.git
cd simplified-dashboard

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open [http://localhost:5000/dashboard](http://localhost:5000/dashboard) for the card view, or [http://localhost:5000/classic](http://localhost:5000/classic) for the classic table. (`/` also opens the dashboard.)

## Configuring `data.csv`

Place `data.csv` next to `app.py`. Columns are matched by header name, so their order can change. A typical file looks like this:

```csv
Resource Name,Link 1,Link 2,Link 3,Icon URL
Grafana,https://grafanaprod.internal.das,https://plpmon002.internal.das:600,https://10.0.0.90:600,grafana.png
Prometheus,https://prometheus.internal.das,https://plpmon003.internal.das:9090,https://10.0.0.91:9090,prometheus.png
```

| Column | Required | Purpose |
| --- | --- | --- |
| `Resource Name` | Yes | Name shown on the card / table row. |
| `Link 1` | No | Usually the proxified address. |
| `Link 2` | No | Usually the FQDN address. |
| `Link 3` | No | Usually the direct IP address. |
| `Icon URL` | No | Icon for the modern dashboard. |

Notes:

- The `Icon URL` column is optional. Older four-column files work unchanged.
- For offline use, put image files in `static/icons/` and set the value to the filename (for example `grafana.png`) or to `/static/icons/grafana.png`. This repo ships the full [Homarr dashboard-icons](https://github.com/homarr-labs/dashboard-icons) PNG set in `static/icons/`, so most common service icons are already available.
- To add another icon, copy a `png/svg/webp/jpg/jpeg/gif` file into `static/icons/` and reference its filename in `data.csv`.
- `http://` and `https://` icon URLs are also supported. If an icon is missing or fails to load, the built-in SVG icon is shown instead.
- Blank lines and rows without a resource name are skipped. Missing links simply are not rendered.
- For safety, links and icons using other URL schemes (for example `javascript:`) are ignored.
- The classic table view does not display icons.

To use a data file elsewhere, set `DASHBOARD_DATA_FILE`. Relative paths are resolved against the application directory.

## Configuration

All settings are environment variables with sensible defaults:

| Variable | Default | Description |
| --- | --- | --- |
| `DASHBOARD_DATA_FILE` | `data.csv` beside `app.py` | Path to the CSV file. |
| `FLASK_HOST` | `0.0.0.0` | Address to listen on. |
| `FLASK_PORT` | `5000` | Port to listen on. |
| `FLASK_DEBUG` | `0` | Set to `1`, `true`, `yes` or `on` to enable Flask debug mode for development. |

Example:

```bash
FLASK_DEBUG=1 FLASK_PORT=5001 python app.py
```

## Deployment with Docker

### Build locally

```bash
docker compose -f docker-compose.local.yml up -d --build
```

This builds the image from the included `Dockerfile`, publishes port `5000`, and mounts `./data.csv` read-only into the container at `/app/data.csv`. Edit the file on the host and reload the page to see changes.

### Use the published image

```bash
docker compose -f docker-compose.remote.yml up -d
```

To refresh the image:

```bash
docker compose -f docker-compose.remote.yml pull
docker compose -f docker-compose.remote.yml up -d --force-recreate
```

Both Compose files use the same image tag: `rajeshprasanth/simplified-dashboard:latest`.

### Publish your own image

`build_and_push.sh` builds and pushes the image. Override the defaults with environment variables if needed:

```bash
DOCKER_USERNAME=your-user TAG=v1 ./build_and_push.sh
```

Set `DOCKER_PASSWORD` to log in non-interactively; otherwise the script prompts for credentials.

### Manage the container

Use the same `-f` file you used to start it:

```bash
docker compose -f docker-compose.local.yml logs -f app
docker compose -f docker-compose.local.yml restart
docker compose -f docker-compose.local.yml down
```

## Tests

Run the test suite locally:

```bash
python -m unittest discover -s tests -v
```

## Project layout

```text
simplified-dashboard/
├── app.py                         # Flask app, CSV loading and routes
├── data.csv                       # Service links and optional icon URLs
├── requirements.txt               # Python dependencies
├── Dockerfile                     # Stable Python image, non-root user, healthcheck
├── docker-compose.local.yml       # Build and run from source
├── docker-compose.remote.yml      # Run the published Docker Hub image
├── build_and_push.sh              # Manual build/push helper
├── templates/
│   ├── dashboard.html             # Modern dashboard view
│   └── index.html                 # Classic table view
├── static/
│   ├── css/                       # Bootstrap + dashboard styles
│   ├── js/                        # Bootstrap + dashboard interactions
│   └── icons/                     # Local icon files (Homarr PNG set + attribution)
└── tests/test_app.py              # Unit and view tests
```

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| No services are listed | Confirm `data.csv` is next to `app.py` (or set `DASHBOARD_DATA_FILE`) and has a header row with a resource name. |
| A link or icon never appears | Only `http://` and `https://` URLs are rendered. Check for typos and that icon images are reachable from the browser. |
| Port 5000 is already in use | Set `FLASK_PORT` (and update the Compose port mapping if using Docker). |
| Changes to `data.csv` are not visible | Reload the page; the CSV is read on every request. For Docker, verify the mount path is `./data.csv:/app/data.csv`. |
| Debug mode will not turn on | Use `FLASK_DEBUG=1`. Debug is intentionally disabled by default. |

## Contributing

Contributions are welcome. Open an issue for bugs or ideas, or submit a pull request with tests for any behavior change.

## License

Licensed under the GNU General Public License v3.0. See [LICENSE](LICENSE) for details.
