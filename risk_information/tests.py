import json

from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from country.models import Country

from .models import RiskInformation

MINIMAL_GEOJSON = json.dumps(
    {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {},
                "geometry": {"type": "Point", "coordinates": [0, 0]},
            }
        ],
    }
).encode("utf-8")


def make_upload(name: str) -> SimpleUploadedFile:
    return SimpleUploadedFile(name, MINIMAL_GEOJSON, content_type="application/geo+json")


class RiskInformationDeferLargeAssetsTests(APITestCase):
    """?defer_large_assets=true on the list and ?defer_geometry=true on the read by
    id null the geometry of damaged-building, damaged-road and floodplain-exposure
    rows only. Without the option nothing changes."""

    def setUp(self):
        self.country = Country.objects.create(short_name="VU", long_name="Vanuatu")
        self.buildings_row = RiskInformation.objects.create(
            title="Damaged Buildings",
            country=self.country,
            upload=make_upload("vu_damaged-buildings.geojson"),
        )
        self.summary_row = RiskInformation.objects.create(
            title="National summary",
            country=self.country,
            upload=make_upload("vu_national_summary.geojson"),
        )
        self.list_url = "/partner_api/v1/risk_information/"

    def row_url(self, row):
        return f"/partner_api/v1/risk_information/{row.pk}/"

    def _geometry_by_id(self, response):
        return {row["id"]: row["geometry"] for row in response.data["results"]}

    def test_list_defer_large_assets_nulls_only_large_rows(self):
        response = self.client.get(self.list_url, {"defer_large_assets": "true"})
        geometry_by_id = self._geometry_by_id(response)
        self.assertIsNone(geometry_by_id[self.buildings_row.pk])
        self.assertIsNotNone(geometry_by_id[self.summary_row.pk])

    def test_list_defer_large_assets_covers_floodplain_exposure(self):
        floodplain_row = RiskInformation.objects.create(
            title="floodplain exposure (REF)",
            country=self.country,
            upload=make_upload("floodplain-exposure.geojson"),
        )
        response = self.client.get(self.list_url, {"defer_large_assets": "true"})
        self.assertIsNone(self._geometry_by_id(response)[floodplain_row.pk])

    def test_list_without_the_option_returns_all_geometry(self):
        geometry_by_id = self._geometry_by_id(self.client.get(self.list_url))
        self.assertIsNotNone(geometry_by_id[self.buildings_row.pk])
        self.assertIsNotNone(geometry_by_id[self.summary_row.pk])

    def test_list_ignores_defer_geometry(self):
        response = self.client.get(self.list_url, {"defer_geometry": "true"})
        self.assertIsNotNone(self._geometry_by_id(response)[self.buildings_row.pk])

    def test_read_by_id_ignores_defer_large_assets(self):
        response = self.client.get(self.row_url(self.buildings_row), {"defer_large_assets": "true"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data["geometry"])

    def test_read_by_id_with_defer_geometry_nulls_a_large_row(self):
        response = self.client.get(self.row_url(self.buildings_row), {"defer_geometry": "true"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["geometry"])
        # the rest of the row is still there, so the client knows what to fetch later
        self.assertEqual(response.data["id"], self.buildings_row.pk)
        self.assertEqual(response.data["title"], "Damaged Buildings")
        self.assertTrue(response.data["upload"])

    def test_read_by_id_with_defer_geometry_leaves_other_rows_alone(self):
        response = self.client.get(self.row_url(self.summary_row), {"defer_geometry": "true"})
        self.assertIsNotNone(response.data["geometry"])

    def test_read_by_id_without_exactly_true_returns_everything(self):
        for params in ({}, {"defer_geometry": "false"}, {"defer_geometry": "1"}):
            response = self.client.get(self.row_url(self.buildings_row), params)
            self.assertIsNotNone(response.data["geometry"], params)
