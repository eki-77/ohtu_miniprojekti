import unittest
from unittest.mock import Mock, patch

from app import app
from doi import get_metadata


class TestDoiMetadata(unittest.TestCase):
    def test_get_metadata_maps_crossref_fields_and_empty_journal(self):
        doi = "10.1234/example"
        response = Mock()
        response.json.return_value = {
            "message": {
                "title": ["Example article"],
                "author": [
                    {"family": "Doe", "given": "Jane"},
                    {"family": "Smith", "given": "John"},
                ],
                "container-title": [],
                "published": {"date-parts": [[2024, 3, 10]]},
                "volume": "12",
                "issue": "4",
            }
        }

        with patch("doi.requests.get", return_value=response) as get:
            metadata = get_metadata(doi)

        self.assertEqual(
            metadata,
            {
                "title": "Example article",
                "author": "Doe, Jane and Smith, John",
                "journal": "",
                "year": 2024,
                "volume": "12",
                "number": "4",
            },
        )
        self.assertTrue(get.call_args.args[0].endswith(doi))
        self.assertEqual(get.call_args.kwargs["timeout"], 10)

    def test_fetch_doi_route_prefills_article_form(self):
        doi = "10.1234/example"
        metadata = {
            "title": "Example article",
            "author": "Doe, Jane",
            "journal": "Example Journal",
            "year": 2024,
            "volume": "12",
            "number": "4",
        }

        with patch("app.get_metadata", return_value=metadata) as fetch:
            response = app.test_client().post("/fetch-doi", data={"doi": doi})

        self.assertEqual(response.status_code, 200)
        fetch.assert_called_once_with(doi)
        page = response.get_data(as_text=True)
        for value in metadata.values():
            self.assertIn(f'value="{value}"', page)


if __name__ == "__main__":
    unittest.main()
