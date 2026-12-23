import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app as dashboard


class LoadDataTests(unittest.TestCase):
    def write_csv(self, text):
        tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(tempdir.cleanup)
        path = Path(tempdir.name) / "data.csv"
        path.write_text(text, encoding="utf-8")
        return path

    def test_loads_expected_columns(self):
        path = self.write_csv(
            "Resource Name,Link 1,Link 2,Link 3\n"
            "Grafana,https://grafana.example,https://fqdn.example,https://10.0.0.1\n"
        )
        self.assertEqual(
            dashboard.load_data(path),
            [
                {
                    "name": "Grafana",
                    "link1": "https://grafana.example",
                    "link2": "https://fqdn.example",
                    "link3": "https://10.0.0.1",
                    "icon": "",
                }
            ],
        )

    def test_missing_file_returns_empty_list(self):
        with tempfile.TemporaryDirectory() as tempdir:
            self.assertEqual(dashboard.load_data(Path(tempdir) / "missing.csv"), [])

    def test_empty_file_returns_empty_list(self):
        self.assertEqual(dashboard.load_data(self.write_csv("")), [])

    def test_incomplete_row_is_padded(self):
        path = self.write_csv(
            "Resource Name,Link 1,Link 2,Link 3\nGrafana,https://grafana.example\n"
        )
        resource = dashboard.load_data(path)[0]
        self.assertEqual(resource["name"], "Grafana")
        self.assertEqual(resource["link1"], "https://grafana.example")
        self.assertEqual(resource["link2"], "")
        self.assertEqual(resource["link3"], "")

    def test_blank_and_unnamed_rows_are_skipped(self):
        path = self.write_csv(
            "Resource Name,Link 1,Link 2,Link 3\n"
            "\n"
            ",https://missing-name.example\n"
            "Valid,https://valid.example\n"
        )
        self.assertEqual([row["name"] for row in dashboard.load_data(path)], ["Valid"])

    def test_unsafe_link_scheme_is_ignored(self):
        path = self.write_csv(
            "Resource Name,Link 1,Link 2,Link 3\n"
            "Bad,javascript:alert(1),https://safe.example\n"
        )
        resource = dashboard.load_data(path)[0]
        self.assertEqual(resource["link1"], "")
        self.assertEqual(resource["link2"], "https://safe.example")

    def test_optional_icon_column_is_loaded(self):
        path = self.write_csv(
            "Resource Name,Link 1,Link 2,Link 3,Icon URL\n"
            "Grafana,https://grafana.example,,,https://icons.example/grafana.png\n"
        )
        self.assertEqual(
            dashboard.load_data(path)[0]["icon"],
            "https://icons.example/grafana.png",
        )

    def test_icons_can_be_named_by_header(self):
        path = self.write_csv(
            "Icon URL,Resource Name,Link 1,Link 2,Link 3\n"
            "https://icons.example/grafana.png,Grafana,https://grafana.example,,\n"
        )
        resource = dashboard.load_data(path)[0]
        self.assertEqual(resource["name"], "Grafana")
        self.assertEqual(resource["icon"], "https://icons.example/grafana.png")

    def test_unsafe_icon_scheme_is_ignored(self):
        path = self.write_csv(
            "Resource Name,Link 1,Link 2,Link 3,Icon URL\n"
            "Bad,https://safe.example,,,javascript:alert(1)\n"
        )
        self.assertEqual(dashboard.load_data(path)[0]["icon"], "")

    def test_classic_renders_resources(self):
        path = self.write_csv(
            "Resource Name,Link 1,Link 2,Link 3\nGrafana,https://grafana.example\n"
        )
        with patch.object(dashboard, "DATA_FILE", path):
            response = dashboard.app.test_client().get("/classic")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Grafana", response.data)
        self.assertIn(b"https://grafana.example", response.data)
        self.assertNotIn(b"Link 2</a>", response.data)

    def test_root_redirects_to_dashboard(self):
        with dashboard.app.test_client() as client:
            response = client.get("/", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/dashboard", response.headers["Location"])


class DashboardViewTests(unittest.TestCase):
    def test_dashboard_renders_service_cards(self):
        with tempfile.TemporaryDirectory() as tempdir:
            path = Path(tempdir) / "data.csv"
            path.write_text(
                "Resource Name,Link 1,Link 2,Link 3\n"
                "Grafana,https://grafana.example\n",
                encoding="utf-8",
            )
            with patch.object(dashboard, "DATA_FILE", path):
                response = dashboard.app.test_client().get("/dashboard")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Grafana", response.data)
        self.assertIn(b"quick-link", response.data)
        self.assertIn(b">Proxy</span>", response.data)
        self.assertIn(b"resource-card", response.data)
        self.assertIn(b"icon-chart", response.data)
        self.assertIn(b"Links available", response.data)
        self.assertIn(b"Classic view", response.data)

    def test_dashboard_renders_optional_icon(self):
        with tempfile.TemporaryDirectory() as tempdir:
            path = Path(tempdir) / "data.csv"
            path.write_text(
                "Resource Name,Link 1,Link 2,Link 3,Icon URL\n"
                "Grafana,https://grafana.example,,,https://icons.example/grafana.png\n",
                encoding="utf-8",
            )
            with patch.object(dashboard, "DATA_FILE", path):
                response = dashboard.app.test_client().get("/dashboard")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'src="https://icons.example/grafana.png"', response.data)
        self.assertIn(b"service-glyph", response.data)

    def test_dashboard_handles_missing_data_file(self):
        with tempfile.TemporaryDirectory() as tempdir:
            with patch.object(dashboard, "DATA_FILE", Path(tempdir) / "missing.csv"):
                response = dashboard.app.test_client().get("/dashboard")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"No services configured", response.data)
        self.assertIn(b"unavailable", response.data)

    def test_classic_view_is_still_available(self):
        with tempfile.TemporaryDirectory() as tempdir:
            path = Path(tempdir) / "data.csv"
            path.write_text(
                "Resource Name,Link 1,Link 2,Link 3\nGrafana,https://grafana.example\n",
                encoding="utf-8",
            )
            with patch.object(dashboard, "DATA_FILE", path):
                response = dashboard.app.test_client().get("/classic")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"<table", response.data)
        self.assertIn(b"Link 1</a>", response.data)
        self.assertIn(b"Dashboard view", response.data)
        self.assertIn(b'href="/dashboard"', response.data)


if __name__ == "__main__":
    unittest.main()
