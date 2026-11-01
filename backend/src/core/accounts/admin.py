from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.http import HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import path, reverse

from core.accounts.forms import AdminProfessorPasswordChangeForm, UserChangeForm, UserCreationForm
from core.accounts.models import AuditEvent, User
from core.accounts.session_utils import invalidate_user_sessions


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("username", "display_name", "role", "whatsapp_number", "is_active")
    list_filter = ("role", "is_active")
    search_fields = ("username", "display_name", "whatsapp_number")
    ordering = ("username",)
    fields = ("username", "display_name", "whatsapp_number", "is_active")

    def _administrator(self, request):
        return (
            request.user.is_authenticated
            and request.user.role == User.Role.ADMINISTRATOR
            and request.user.is_superuser
        )

    def has_view_permission(self, request, obj=None):
        return self._administrator(request)

    def has_add_permission(self, request):
        return self._administrator(request)

    def has_change_permission(self, request, obj=None):
        return self._administrator(request) and (obj is None or obj.role == User.Role.PROFESSOR)

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return super().get_queryset(request).filter(role=User.Role.PROFESSOR)

    def changelist_view(self, request, extra_context=None):
        if request.user.is_authenticated and request.user.role == User.Role.ADMINISTRATOR:
            messages.info(
                request,
                "Para a gestão cotidiana de Professores, use a área operacional do sistema.",
            )
        return super().changelist_view(request, extra_context)

    def get_form(self, request, obj=None, **kwargs):
        kwargs["form"] = UserCreationForm if obj is None else UserChangeForm
        return super().get_form(request, obj, **kwargs)

    def get_fields(self, request, obj=None):
        if obj is None:
            return (
                "username",
                "display_name",
                "whatsapp_number",
                "password1",
                "password2",
                "is_active",
            )
        return self.fields

    def save_model(self, request, obj, form, change):
        creating = not change
        was_active = obj.is_active
        original = None
        if change:
            original = User.objects.get(pk=obj.pk)
        if creating:
            obj.role = User.Role.PROFESSOR
            obj.must_change_password = True
            obj.set_password(form.cleaned_data["password1"])
        try:
            obj.full_clean(exclude={"password"})
        except ValidationError as error:
            form.add_error(None, error)
            return
        super().save_model(request, obj, form, change)
        if change and was_active and not obj.is_active:
            invalidate_user_sessions(obj)
        if change and original and original.is_active != obj.is_active:
            AuditEvent.objects.create(
                actor=request.user,
                action="deactivate_professor" if not obj.is_active else "reactivate_professor",
                entity_type="User",
                entity_id=str(obj.pk),
            )
        action = "create_professor" if creating else "update_professor"
        if not (change and original and original.is_active != obj.is_active):
            AuditEvent.objects.create(
                actor=request.user,
                action=action,
                entity_type="User",
                entity_id=str(obj.pk),
                details={"role": obj.role, "is_active": obj.is_active},
            )

    actions = ("deactivate_professors", "reactivate_professors")

    def get_urls(self):
        return [
            path(
                "<path:object_id>/set-password/",
                self.admin_site.admin_view(self.set_password_view),
                name="accounts_user_set_password",
            ),
        ] + super().get_urls()

    def set_password_view(self, request, object_id):
        user = self.get_object(request, object_id)
        if user is None or user.role != User.Role.PROFESSOR:
            return HttpResponseRedirect(reverse("admin:accounts_user_changelist"))
        if request.method == "POST":
            form = AdminProfessorPasswordChangeForm(request.POST, user=user)
            if form.is_valid():
                user.set_password(form.cleaned_data["password1"])
                user.must_change_password = True
                user.save(update_fields=["password", "must_change_password"])
                from django.contrib.auth import update_session_auth_hash

                update_session_auth_hash(request, request.user)
                invalidate_user_sessions(user)
                AuditEvent.objects.create(
                    actor=request.user,
                    action="reset_professor_password",
                    entity_type="User",
                    entity_id=str(user.pk),
                )
                self.message_user(
                    request,
                    "Senha temporária definida. O Professor deverá alterá-la ao entrar.",
                    messages.SUCCESS,
                )
                return HttpResponseRedirect(reverse("admin:accounts_user_change", args=[user.pk]))
        else:
            form = AdminProfessorPasswordChangeForm(user=user)
        context = {
            **self.admin_site.each_context(request),
            "title": "Redefinir senha do Professor",
            "opts": self.model._meta,
            "original": user,
            "form": form,
            "preserved_filters": self.get_preserved_filters(request),
        }
        return TemplateResponse(request, "admin/accounts/user/set_password.html", context)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = extra_context or {}
        extra_context["password_reset_url"] = reverse(
            "admin:accounts_user_set_password", args=[object_id]
        )
        return super().change_view(request, object_id, form_url, extra_context)

    @admin.action(description="Desativar Professores selecionados")
    def deactivate_professors(self, request, queryset):
        users = list(queryset.filter(role=User.Role.PROFESSOR, is_active=True))
        for user in users:
            user.is_active = False
            user.save(update_fields=["is_active"])
            invalidate_user_sessions(user)
            AuditEvent.objects.create(
                actor=request.user,
                action="deactivate_professor",
                entity_type="User",
                entity_id=str(user.pk),
            )
        self.message_user(request, f"{len(users)} Professor(es) desativado(s).", messages.SUCCESS)

    @admin.action(description="Reativar Professores selecionados")
    def reactivate_professors(self, request, queryset):
        users = list(queryset.filter(role=User.Role.PROFESSOR, is_active=False))
        for user in users:
            user.is_active = True
            user.save(update_fields=["is_active"])
            AuditEvent.objects.create(
                actor=request.user,
                action="reactivate_professor",
                entity_type="User",
                entity_id=str(user.pk),
            )
        self.message_user(request, f"{len(users)} Professor(es) reativado(s).", messages.SUCCESS)


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "entity_type", "entity_id", "result")
    list_filter = ("action", "entity_type", "result")
    readonly_fields = tuple(field.name for field in AuditEvent._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
