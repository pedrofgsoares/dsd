import copy
from abc import abstractmethod
from uuid import UUID

import requests


class PhormigaAPI:
    def __init__(self):
        self.limit = None

    def with_limit(self, limit):
        clone = copy.copy(self)
        clone.limit = limit
        return clone

    @abstractmethod
    def search_departments(self, search):
        pass

    @abstractmethod
    def search_programmes(self, search):
        pass

    @abstractmethod
    def search_occurrences(self, programme: UUID, year: int, semester: int, search: str):
        pass

    @abstractmethod
    def get_programme(self, id):
        pass

    @abstractmethod
    def get_department(self, id):
        pass

    @abstractmethod
    def get_institution(self, id):
        pass

    @abstractmethod
    def get_occurrence(self, id):
        pass

    @abstractmethod
    def get_course(self, id):
        pass


class PhormigaRealAPI(PhormigaAPI):
    def __init__(self, phormiga_api_url, phormiga_api_token):
        super().__init__()
        self.phormiga_api_url = phormiga_api_url
        self.phormiga_api_token = phormiga_api_token

    def _make_request(self, endpoint, params=None):
        headers = {"Authorization": f"Bearer {self.phormiga_api_token}"}

        response = requests.get(
            f"{self.phormiga_api_url}{endpoint}", params=params, headers=headers
        )

        if response.status_code == 200:
            return response.json()
        else:
            response.raise_for_status()

    def _make_list_request(self, endpoint, params):
        results = []
        page = 1

        while self.limit is None or len(results) < self.limit:
            params["page"] = page
            response_data = self._make_request(endpoint, params)
            items = response_data.get("items", [])

            results.extend(items)

            if items is None or len(items) == 0:
                break

            page += 1

        if self.limit is not None:
            return results[: self.limit]

        return results

    def search_programmes(self, search):
        params = {"search": search}
        return self._make_list_request("/classes/programme", params)

    def get_programme(self, id):
        return self._make_request(f"/classes/programme/{id}")

    def search_departments(self, search):
        params = {"search": search}
        return self._make_list_request("/structure/unit", params)
    
    def search_institutions(self, search):
        params = {"search": search}
        return self._make_list_request("/structure/institution", params)

    def get_department(self, id):
        return self._make_request(f"/structure/unit/{id}")

    def get_institution(self, id):
        return self._make_request(f"/structure/institution/{id}")

    def search_occurrences(self, programme: UUID, year: int, semester: int, search: str):
        params = {"search": search}
        return self._make_list_request(
            f"/classes/{programme}/{year}/{semester}/occurrence", params
        )

    def get_occurrence(self, id):
        return self._make_request(f"/classes/occurrence/{id}")

    def search_courses(self, search):
        params = {"search": search}
        return self._make_list_request("/classes/course", params)
    
    def get_course(self, id):
        return self._make_request(f"/classes/course/{id}")

    def search_teachers(self, search):
        params = {"search": search}
        return self._make_list_request("/people/worker", params)
    
    def search_occurrence_semester(self, year: int, semester: str, search: str):
        params = {"search": search}
        if (semester == "A"):
            semester = "1S"
        if (not semester.endswith("S")):
            semester = semester + "S"
        return self._make_list_request(
            f"/classes/{year}/{semester}/occurrence", params
        )
    
    def get_occurrences_course_year(self, course_id: str, year: int):
        try:
            if (2000 <= int(year) <= 3000):
                return self._make_list_request(
                    f"/classes/course/{course_id}/{year}/occurrence", {})
            return []
        except (ValueError, TypeError):
            return[]

    def get_occurrence_editions(self, occurrence: UUID):
        return self._make_request(f"/classes/occurrence/{occurrence}/edition")

    def get_plan(self, plan: UUID):
        return self._make_request(f"/classes/plan/{plan}")

    def get_teacher(self, id):
        return self._make_request(f"/people/worker/{id}")

    def __str__(self):
        return "Phormiga API"


class PhormigaMockAPI(PhormigaAPI):
    programmes = [
        {
            "id": "8073b667-86c8-4d22-9ffc-0ec9873e279f",
            "sigarra": 22862,
            "code": "MC54",
            "name": "Mestrado em Engenharia Informática e Computação",
            "acronym": "M.EIC",
            "type": "Mestrado",
        },
        {
            "id": "3bc8295b-f1c3-49c0-ac90-d1ae2d2cfbb0",
            "sigarra": 22841,
            "code": "L224",
            "name": "Licenciatura em Engenharia Informática e Computação",
            "acronym": "L.EIC",
            "type": "Licenciatura",
        },
    ]

    def search_programmes(self, search):
        return [
            program
            for program in self.programmes
            if program["name"].lower().startswith(search.lower())
        ]

    def get_programme(self, id):
        return next((program for program in self.programmes if program["id"] == id), None)

    def __str__(self):
        return "Phormiga Mock API"
