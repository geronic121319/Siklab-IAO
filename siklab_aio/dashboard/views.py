from django.shortcuts import render


def index(request):
    """Render the SIKLAB.AIO landing page."""
    return render(request, "dashboard/index.html")


def login_view(request):
    """Render the SIKLAB.AIO operator login page."""
    return render(request, "dashboard/login.html")
