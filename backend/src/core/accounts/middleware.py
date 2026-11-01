from django.shortcuts import redirect

from core.accounts.models import User, UserSession


class AdminPasswordChangeMiddleware:
    """Keep an initial administrator password change mandatory for Django Admin too."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if request.path.startswith("/core/admin/"):
            if not user.is_authenticated:
                return self.get_response(request)
            if user.role != User.Role.ADMINISTRATOR or user.must_change_password:
                return redirect("/")
            if request.session.session_key:
                UserSession.objects.update_or_create(
                    session_key=request.session.session_key,
                    defaults={"user": user},
                )
                request.session.set_expiry(30 * 60)
        return self.get_response(request)
