from django.test import TestCase, override_settings

from apps.external_api.factory import ApiFactory
from apps.external_api.phormiga import PhormigaMockAPI, PhormigaRealAPI


class TestApiFactory(TestCase):
    @override_settings(PHORMIGA_USE_MOCK=True)
    def test_phormiga_with_mock(self):
        factory = ApiFactory()
        api = factory.phormiga()
        self.assertIsInstance(api, PhormigaMockAPI)

    @override_settings(PHORMIGA_USE_MOCK=False)
    def test_phormiga_with_real(self):
        factory = ApiFactory()
        api = factory.phormiga()
        self.assertIsInstance(api, PhormigaRealAPI)


class TestPhormigaMockAPI(TestCase):
    def setUp(self):
        self.mock_api = PhormigaMockAPI()

    def test_search_programmes_by_name(self):
        results = self.mock_api.search_programmes("Mestrado")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "Mestrado em Engenharia Informática e Computação")

    def test_search_programmes_case_insensitive(self):
        results = self.mock_api.search_programmes("mestrado")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "Mestrado em Engenharia Informática e Computação")

    def test_search_programmes_no_results(self):
        results = self.mock_api.search_programmes("PhD")
        self.assertEqual(len(results), 0)
