from django.conf import settings

from apps.external_api.phormiga import PhormigaAPI, PhormigaMockAPI, PhormigaRealAPI


class ApiFactory:
    def phormiga(self) -> PhormigaAPI:
        if settings.PHORMIGA_USE_MOCK:
            return PhormigaMockAPI()

        return PhormigaRealAPI(settings.PHORMIGA_API_URL, settings.PHORMIGA_API_TOKEN)
