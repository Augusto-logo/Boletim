from django.contrib.auth import logout
from django.shortcuts import redirect

from accounts.models import User, UserSession


class RequiredPasswordChangeMiddleware:
    allowed_paths = {
        "/login/",
        "/accounts/password/change/required/",
        "/logout/",
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if request.path.startswith("/admin/") and (
            not user.is_authenticated or user.role != User.Role.ADMINISTRATOR
        ):
            return redirect("accounts:login")
        if user.is_authenticated:
            if not user.is_active:
                logout(request)
                return redirect("accounts:login")
            if user.role not in {User.Role.ADMINISTRATOR, User.Role.PROFESSOR}:
                logout(request)
                return redirect("accounts:login")
            if request.session.session_key:
                UserSession.objects.update_or_create(
                    session_key=request.session.session_key,
                    defaults={"user": user},
                )
            request.session.set_expiry(30 * 60)
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if (
            request.user.is_authenticated
            and request.user.must_change_password
            and request.path not in self.allowed_paths
        ):
            return redirect("accounts:password_change_required")
        return None


class SlidingSessionExpiryMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            request.session.set_expiry(30 * 60)
            request.session.modified = True
        return self.get_response(request)
