from apps.programmes.models import Year


def programmes_context(request):
    return {"years": Year.objects.order_by('year')}
