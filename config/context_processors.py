from django.conf import settings


def sigarra_mode(request):
    return {"sigarraMode": request.session.get("sigarraMode", True)}


def debug_flag(request):
    return {"DEBUG": settings.DEBUG}
