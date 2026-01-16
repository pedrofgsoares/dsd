import os

import requests
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import redirect
from django.urls import resolve, reverse

from config import settings


class SessionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        match = resolve(request.path)

        if not request.user.is_superuser and match.app_name == "admin":
            return redirect(reverse("home"))

        if request.user.is_authenticated:
            if request.user.email.lower() not in settings.AUTHORIZED:
                return HttpResponseForbidden(f"User has no access: {request.user.email}")

            return self.get_response(request)

        session_id = request.GET["session_id"] if "session_id" in request.GET else None

        auth_url = os.environ["AUTH_URL"]
        if not session_id:
            return redirect(f"{auth_url}?next={request.path}")
        else:
            self.authenticate(request, session_id)
            return redirect(request.path_info)

    @transaction.atomic
    def authenticate(self, request, session_id):
        auth_url = os.environ["AUTH_URL"]
        response = requests.get(f"{auth_url}/user.php?id={session_id}")

        if response.status_code == 200:
            user_data = response.json()

            user_email = user_data["username"]
            # user_short_name = user_data["short_name"]
            user_first_name = user_data["first_name"]
            user_last_name = user_data["last_name"]

            user, _ = User.objects.get_or_create(
                username=user_email,
                defaults={
                    "email": user_email,
                    # "short_name": user_short_name,
                    "first_name": user_first_name,
                    "last_name": user_last_name,
                    "password": "",
                },
            )

            login(request, user, backend="django.contrib.auth.backends.ModelBackend")

            return user

        return None
