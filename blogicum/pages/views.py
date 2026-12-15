from django.contrib.auth.models import AnonymousUser
from django.shortcuts import render
from django.views.generic import TemplateView


class AboutView(TemplateView):
    template_name = "pages/about.html"


class RulesView(TemplateView):
    template_name = "pages/rules.html"


def csrf_failure(request, reason=""):
    if not hasattr(request, "user"):
        request.user = AnonymousUser()
    return render(request, "pages/403csrf.html", status=403)


def permission_denied(request, exception=None):
    return render(request, "pages/403csrf.html", status=403)


def page_not_found(request, exception=None):
    return render(request, "pages/404.html", status=404)


def server_error(request):
    return render(request, "pages/500.html", status=500)
