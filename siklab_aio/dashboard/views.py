from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST


def _authenticate_operator(request, identifier, password):
    """Authenticate by username first, then fall back to case-insensitive email lookup."""
    user = authenticate(request, username=identifier, password=password)
    if user is not None:
        return user

    if "@" in identifier:
        User = get_user_model()
        for candidate in User.objects.filter(email__iexact=identifier, is_active=True):
            user = authenticate(
                request,
                username=candidate.get_username(),
                password=password,
            )
            if user is not None:
                return user

    return None


def index(request):
    """Render the SIKLAB.AIO landing page."""
    return render(request, "dashboard/index.html")


def login_view(request):
    """Authenticate an operator against SQLite or render the login page."""
    if request.user.is_authenticated:
        return redirect("dashboard:home")

    next_url = request.POST.get("next") or request.GET.get("next", "")
    context = {
        "next": next_url,
        "operator_id": "",
        "remember": False,
        "error_message": "",
    }

    if request.method == "POST":
        operator_id = request.POST.get("operator_id", "").strip()
        passcode = request.POST.get("passcode", "")
        remember = bool(request.POST.get("remember"))

        context["operator_id"] = operator_id
        context["remember"] = remember

        if not operator_id or not passcode:
            context["error_message"] = (
                "Please enter both your Operator ID/Email and Passcode."
            )
            return render(request, "dashboard/login.html", context)

        user = _authenticate_operator(request, operator_id, passcode)
        if user is None:
            context["error_message"] = "Invalid Operator ID/Email or passcode."
            return render(request, "dashboard/login.html", context)

        login(request, user)
        if remember:
            request.session.set_expiry(None)
        else:
            request.session.set_expiry(0)

        if next_url and url_has_allowed_host_and_scheme(
            url=next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)

        return redirect("dashboard:home")

    return render(request, "dashboard/login.html", context)


@require_POST
def logout_view(request):
    """Sign out the current user and return to the login page."""
    logout(request)
    return redirect("dashboard:login")


@login_required
def dashboard_home(request):
    """Render the protected operator dashboard placeholder."""
    return render(request, "dashboard/dashboard.html")
