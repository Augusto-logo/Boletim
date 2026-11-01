import hashlib

from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, SetPasswordForm
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError

from core.accounts.models import User


class AccountsAuthenticationForm(AuthenticationForm):
    def _throttle_key(self):
        remote_addr = self.request.META.get("REMOTE_ADDR", "unknown")
        identity = f"{self.data.get('username', '').strip().lower()}:{remote_addr}"
        digest = hashlib.sha256(identity.encode()).hexdigest()
        return f"accounts:login:{digest}"

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()

    def clean(self):
        key = self._throttle_key()
        attempts = cache.get(key, 0)
        limit = settings.ACCOUNTS_LOGIN_MAX_ATTEMPTS
        if limit and attempts >= limit:
            raise ValidationError(
                "Muitas tentativas de acesso. Aguarde antes de tentar novamente.",
                code="login_throttled",
            )
        try:
            cleaned_data = super().clean()
        except ValidationError:
            cache.set(key, attempts + 1, settings.ACCOUNTS_LOGIN_COOLDOWN_SECONDS)
            raise
        cache.delete(key)
        return cleaned_data

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.role not in {User.Role.ADMINISTRATOR, User.Role.PROFESSOR}:
            raise ValidationError("Esta conta não pode acessar o sistema.", code="invalid_login")


class AdministratorPasswordValidationMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].help_text = "Use pelo menos 4 caracteres."
        self.fields["new_password2"].help_text = "Digite a mesma senha novamente."

    def validate_password_for_user(self, user, password_field_name="new_password2"):
        password = self.cleaned_data.get(password_field_name)
        if password and len(password) < 4:
            self.add_error(
                password_field_name,
                forms.ValidationError("A senha deve ter pelo menos 4 caracteres."),
            )


class RequiredPasswordChangeForm(SetPasswordForm):
    pass


class AdministratorRequiredPasswordChangeForm(
    AdministratorPasswordValidationMixin, SetPasswordForm
):
    pass


class AdminOwnPasswordChangeForm(AdministratorPasswordValidationMixin, PasswordChangeForm):
    pass


class AdminProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("display_name", "whatsapp_number")
        labels = {
            "display_name": "Nome",
            "whatsapp_number": "Número remetente institucional (E.164)",
        }
        help_texts = {
            "whatsapp_number": "Opcional até configurar o WhatsApp. Exemplo: +5531999990000.",
        }

    def clean_whatsapp_number(self):
        number = self.cleaned_data["whatsapp_number"].strip()
        if number and not number.startswith("+"):
            raise forms.ValidationError("Informe o número em formato E.164, começando por +.")
        return number


class UserCreationForm(forms.ModelForm):
    password1 = forms.CharField(label="Senha temporária", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirme a senha", widget=forms.PasswordInput)
    whatsapp_number = forms.CharField(
        label="Telefone WhatsApp",
        help_text="Informe DDD e número usando somente dígitos. Exemplo: (33) 999990000.",
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "tel-national"}),
    )

    class Meta:
        model = User
        fields = ("username", "display_name", "whatsapp_number", "is_active")

    def _get_validation_exclusions(self):
        exclude = super()._get_validation_exclusions()
        exclude.discard("whatsapp_number")
        exclude.discard("display_name")
        return exclude

    def clean(self):
        cleaned_data = super().clean()
        self.instance.role = User.Role.PROFESSOR
        self.instance.whatsapp_number = cleaned_data.get("whatsapp_number", "")
        self.instance.display_name = cleaned_data.get("display_name", "")
        return cleaned_data

    def clean_whatsapp_number(self):
        number = self.cleaned_data["whatsapp_number"]
        if not number.isascii() or not number.isdigit() or len(number) not in {10, 11}:
            raise forms.ValidationError(
                "Informe DDD e número com 10 ou 11 dígitos, usando somente números."
            )
        return number

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("As senhas não correspondem.")
        if password2:
            validate_password(password2, self.instance)
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.PROFESSOR
        user.must_change_password = True
        user.set_password(self.cleaned_data["password1"])
        user.full_clean(exclude={"password", "last_login"})
        if commit:
            user.save()
        return user


class UserChangeForm(forms.ModelForm):
    whatsapp_number = forms.CharField(
        label="Telefone WhatsApp",
        help_text="Informe DDD e número usando somente dígitos. Exemplo: 31999990000.",
        widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "tel-national"}),
    )

    class Meta:
        model = User
        fields = (
            "username",
            "display_name",
            "whatsapp_number",
            "is_active",
        )

    def _get_validation_exclusions(self):
        exclude = super()._get_validation_exclusions()
        exclude.discard("whatsapp_number")
        exclude.discard("display_name")
        return exclude

    def clean(self):
        cleaned_data = super().clean()
        self.instance.role = User.Role.PROFESSOR
        self.instance.whatsapp_number = cleaned_data.get("whatsapp_number", "")
        self.instance.display_name = cleaned_data.get("display_name", "")
        return cleaned_data

    def clean_whatsapp_number(self):
        number = self.cleaned_data["whatsapp_number"]
        if not number.isascii() or not number.isdigit() or len(number) not in {10, 11}:
            raise forms.ValidationError(
                "Informe DDD e número com 10 ou 11 dígitos, usando somente números."
            )
        return number

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        number = self.instance.whatsapp_number
        if number.startswith("+55"):
            self.initial["whatsapp_number"] = number[3:]


class AdminProfessorPasswordChangeForm(forms.Form):
    password1 = forms.CharField(label="Senha temporária", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirme a senha", widget=forms.PasswordInput)

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("password1") != cleaned_data.get("password2"):
            self.add_error("password2", "As senhas não correspondem.")
        elif cleaned_data.get("password1"):
            validate_password(cleaned_data["password1"], self.user)
        return cleaned_data
