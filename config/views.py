from django.shortcuts import redirect
from django.views.decorators.http import require_POST


@require_POST
def switchSigarra(request):
    request.session['sigarraMode'] = request.POST.get('sigarraMode')
    return redirect(request.META.get('HTTP_REFERER', '/'))
