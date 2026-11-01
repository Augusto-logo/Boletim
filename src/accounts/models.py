import re

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.functions import Lower


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, username, password, **extra_fields):
        if not username:
            raise ValueError("Username is required.")
        username = self.model.normalize_username(username).strip().lower()
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.full_clean(exclude={"password", "last_login"})
        user.save(using=self._db)
        return user

    def create_user(self, username, password=None, **extra_fields):
        if extra_fields.get("role") == User.Role.ADMINISTRATOR:
            raise ValueError("Use create_superuser to create the administrator account.")
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("role", User.Role.PROFESSOR)
        if extra_fields.get("role") == User.Role.PROFESSOR:
            extra_fields.setdefault("must_change_password", True)
        return self._create_user(username, password, **extra_fields)

    def create_superuser(self, username, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", User.Role.ADMINISTRATOR)
        if extra_fields.get("role") != User.Role.ADMINISTRATOR:
            raise ValueError("Superusers must have the administrator role.")
        extra_fields.setdefault("must_change_password", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Administrator must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Administrator must have is_superuser=True.")
        return self._create_user(username, password, **extra_fields)


def normalize_br_phone(value):
    if not value:
        return value
    digits = re.sub(r"\D", "", value)
    if digits.startswith("55") and len(digits) in {12, 13}:
        digits = digits[2:]
    if len(digits) not in {10, 11}:
        raise ValidationError("Informe um telefone brasileiro com DDD válido.")
    return f"+55{digits}"


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        ADMINISTRATOR = "administrator", "Administrador"
        PROFESSOR = "professor", "Professor"

    username = models.CharField(max_length=150)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.PROFESSOR)
    display_name = models.CharField(max_length=200, blank=True)
    whatsapp_number = models.CharField(
        max_length=16,
        blank=True,
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    must_change_password = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = []

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["username"], name="accounts_username_unique"),
            models.UniqueConstraint(Lower("username"), name="accounts_username_ci_unique"),
            models.UniqueConstraint(
                fields=["role"],
                condition=models.Q(role="administrator"),
                name="accounts_single_administrator",
            ),
            models.UniqueConstraint(
                fields=["whatsapp_number"],
                condition=models.Q(role="professor"),
                name="accounts_professor_phone_unique",
            ),
        ]
        indexes = [models.Index(fields=["role", "is_active"])]

    def clean(self):
        super().clean()
        self.username = self.username.strip().lower()
        if self.role == self.Role.ADMINISTRATOR:
            self.is_staff = True
            self.is_superuser = True
            if not self.display_name:
                self.display_name = self.username
            self.whatsapp_number = self.whatsapp_number.strip()
            if self.whatsapp_number and not re.fullmatch(r"\+\d{8,15}", self.whatsapp_number):
                raise ValidationError({"whatsapp_number": "Informe o número remetente em E.164."})
        else:
            self.is_superuser = False
            self.is_staff = False
            if not self.display_name.strip():
                self.display_name = self.username
            if self.whatsapp_number:
                self.whatsapp_number = normalize_br_phone(self.whatsapp_number)
            elif self.role == self.Role.PROFESSOR:
                raise ValidationError(
                    {"whatsapp_number": "Telefone WhatsApp do Professor é obrigatório."}
                )

    def save(self, *args, **kwargs):
        self.full_clean(exclude={"password", "last_login"})
        if self.role == self.Role.ADMINISTRATOR and self.pk:
            if type(self).objects.filter(role=self.Role.ADMINISTRATOR).exclude(pk=self.pk).exists():
                raise ValidationError("Só pode existir uma conta Administrador.")
        if self.role == self.Role.ADMINISTRATOR and not self.must_change_password:
            self.whatsapp_number = self.whatsapp_number.strip()
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.display_name or self.username


class AuditEvent(models.Model):
    actor = models.ForeignKey(User, on_delete=models.PROTECT, related_name="audit_events")
    action = models.CharField(max_length=80)
    entity_type = models.CharField(max_length=80)
    entity_id = models.CharField(max_length=80)
    result = models.CharField(max_length=20, default="success")
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} {self.entity_type}:{self.entity_id}"


class UserSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="account_sessions")
    session_key = models.CharField(max_length=40, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user_id}:{self.session_key}"
