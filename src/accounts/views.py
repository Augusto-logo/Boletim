from django.contrib import messages
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_http_methods, require_POST

from accounts.forms import (
    AccountsAuthenticationForm,
    AdministratorRequiredPasswordChangeForm,
    AdminOwnPasswordChangeForm,
    AdminProfessorPasswordChangeForm,
    AdminProfileForm,
    RequiredPasswordChangeForm,
    UserChangeForm,
    UserCreationForm,
)
from accounts.models import AuditEvent, User
from accounts.session_utils import invalidate_user_sessions


class AccountsLoginView(LoginView):
    authentication_form = AccountsAuthenticationForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def get_success_url(self):
        if self.request.user.must_change_password:
            return reverse_lazy("accounts:password_change_required")
        if self.request.user.role == User.Role.ADMINISTRATOR:
            return reverse_lazy("accounts:admin_dashboard")
        return reverse_lazy("accounts:home")


def _require_user_role(request, role):
    if not request.user.is_authenticated or not request.user.is_active:
        raise PermissionDenied
    if request.user.role != role:
        raise PermissionDenied


@login_required
@require_http_methods(["GET", "POST"])
def password_change_required(request):
    if not request.user.must_change_password:
        return redirect("accounts:home")
    if request.method == "POST":
        form_class = (
            AdministratorRequiredPasswordChangeForm
            if request.user.role == User.Role.ADMINISTRATOR
            else RequiredPasswordChangeForm
        )
        form = form_class(request.user, request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.must_change_password = False
            user.save(update_fields=["password", "must_change_password"])
            update_session_auth_hash(request, user)
            messages.success(request, "Senha alterada com sucesso.")
            if user.role == User.Role.ADMINISTRATOR:
                return redirect("accounts:admin_dashboard")
            return redirect("accounts:home")
    else:
        form_class = (
            AdministratorRequiredPasswordChangeForm
            if request.user.role == User.Role.ADMINISTRATOR
            else RequiredPasswordChangeForm
        )
        form = form_class(request.user)
    return render(request, "accounts/password_change.html", {"form": form, "required": True})


@login_required
@require_http_methods(["GET", "POST"])
def change_password(request):
    if request.user.must_change_password:
        return redirect("accounts:password_change_required")
    _require_user_role(request, User.Role.ADMINISTRATOR)
    if request.method == "POST":
        form = AdminOwnPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.save(update_fields=["password"])
            update_session_auth_hash(request, user)
            _invalidate_other_sessions(request, user)
            AuditEvent.objects.create(
                actor=user,
                action="change_own_password",
                entity_type="User",
                entity_id=str(user.pk),
            )
            messages.success(request, "Senha alterada. Outras sessões foram invalidadas.")
            return redirect("accounts:admin_dashboard")
    else:
        form = AdminOwnPasswordChangeForm(request.user)
    return render(request, "accounts/password_change.html", {"form": form, "required": False})


@login_required
@require_http_methods(["GET", "POST"])
def admin_profile(request):
    if request.user.must_change_password:
        return redirect("accounts:password_change_required")
    _require_user_role(request, User.Role.ADMINISTRATOR)
    if not request.user.is_superuser:
        raise PermissionDenied
    if request.method == "POST":
        form = AdminProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            user = form.save()
            AuditEvent.objects.create(
                actor=user,
                action="update_administrator_profile",
                entity_type="User",
                entity_id=str(user.pk),
                details={"sender_number_configured": bool(user.whatsapp_number)},
            )
            messages.success(request, "Perfil atualizado.")
            return redirect("accounts:admin_dashboard")
    else:
        form = AdminProfileForm(instance=request.user)
    return render(request, "accounts/admin_profile.html", {"form": form})


@login_required
@require_POST
def logout_view(request):
    if request.session.session_key:
        from accounts.models import UserSession

        UserSession.objects.filter(session_key=request.session.session_key).delete()
    logout(request)
    return redirect("accounts:login")


def _invalidate_other_sessions(request, user):
    from accounts.models import UserSession

    current_session_key = request.session.session_key
    old_session_keys = user.account_sessions.exclude(session_key=current_session_key).values_list(
        "session_key", flat=True
    )
    from django.contrib.sessions.models import Session

    Session.objects.filter(session_key__in=old_session_keys).delete()
    UserSession.objects.filter(user=user).exclude(session_key=current_session_key).delete()


def _require_administrator(request):
    _require_user_role(request, User.Role.ADMINISTRATOR)
    if not request.user.is_superuser:
        raise PermissionDenied


@login_required
def admin_dashboard(request):
    _require_administrator(request)
    return render(request, "accounts/admin_dashboard.html")


@login_required
def professor_list(request):
    _require_administrator(request)
    professors = User.objects.filter(role=User.Role.PROFESSOR).order_by("display_name", "username")
    return render(request, "accounts/professor_list.html", {"professors": professors})


@login_required
@require_http_methods(["GET", "POST"])
def professor_create(request):
    _require_administrator(request)
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            professor = form.save()
            AuditEvent.objects.create(
                actor=request.user,
                action="create_professor",
                entity_type="User",
                entity_id=str(professor.pk),
                details={"role": professor.role, "is_active": professor.is_active},
            )
            messages.success(request, "Professor cadastrado.")
            return redirect("accounts:professor_list")
    else:
        form = UserCreationForm()
    return render(request, "accounts/professor_form.html", {"form": form, "creating": True})


@login_required
@require_http_methods(["GET", "POST"])
def professor_edit(request, professor_id):
    _require_administrator(request)
    professor = get_object_or_404(User, pk=professor_id, role=User.Role.PROFESSOR)
    original_is_active = professor.is_active
    original = {
        "username": professor.username,
        "display_name": professor.display_name,
        "whatsapp_number": professor.whatsapp_number,
        "is_active": professor.is_active,
    }
    if request.method == "POST":
        form = UserChangeForm(request.POST, instance=professor)
        if form.is_valid():
            professor = form.save(commit=False)
            professor.save()
            if original_is_active != professor.is_active:
                if not professor.is_active:
                    invalidate_user_sessions(professor)
                action = "reactivate_professor" if professor.is_active else "deactivate_professor"
            else:
                action = "update_professor"
            AuditEvent.objects.create(
                actor=request.user,
                action=action,
                entity_type="User",
                entity_id=str(professor.pk),
                details={
                    "role": professor.role,
                    "is_active": professor.is_active,
                    "changed_fields": [
                        field
                        for field, old_value in original.items()
                        if old_value != getattr(professor, field)
                    ],
                },
            )
            messages.success(request, "Cadastro do Professor atualizado.")
            return redirect("accounts:professor_list")
    else:
        form = UserChangeForm(instance=professor)
    return render(
        request,
        "accounts/professor_form.html",
        {"form": form, "creating": False, "professor": professor},
    )


@login_required
@require_POST
def professor_set_active(request, professor_id, active):
    _require_administrator(request)
    if active not in {"ativar", "desativar"}:
        raise Http404
    professor = get_object_or_404(User, pk=professor_id, role=User.Role.PROFESSOR)
    desired_active = active == "ativar"
    if professor.is_active != desired_active:
        professor.is_active = desired_active
        professor.save(update_fields=["is_active"])
        if not desired_active:
            invalidate_user_sessions(professor)
        AuditEvent.objects.create(
            actor=request.user,
            action="reactivate_professor" if desired_active else "deactivate_professor",
            entity_type="User",
            entity_id=str(professor.pk),
        )
        messages.success(
            request,
            "Professor reativado." if desired_active else "Professor desativado.",
        )
    return redirect("accounts:professor_list")


@login_required
@require_http_methods(["GET", "POST"])
def professor_password_reset(request, professor_id):
    _require_administrator(request)
    professor = get_object_or_404(User, pk=professor_id, role=User.Role.PROFESSOR)
    if request.method == "POST":
        form = AdminProfessorPasswordChangeForm(request.POST, user=professor)
        if form.is_valid():
            professor.set_password(form.cleaned_data["password1"])
            professor.must_change_password = True
            professor.save(update_fields=["password", "must_change_password"])
            invalidate_user_sessions(professor)
            AuditEvent.objects.create(
                actor=request.user,
                action="reset_professor_password",
                entity_type="User",
                entity_id=str(professor.pk),
            )
            messages.success(request, "Senha temporária definida para o Professor.")
            return redirect("accounts:professor_list")
    else:
        form = AdminProfessorPasswordChangeForm(user=professor)
    return render(
        request,
        "accounts/professor_password_reset.html",
        {"form": form, "professor": professor},
    )


def home(request):
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    if request.user.must_change_password:
        return redirect("accounts:password_change_required")
    if request.user.role == User.Role.ADMINISTRATOR:
        return redirect("accounts:admin_dashboard")
    return render(request, "accounts/professor_home.html")
