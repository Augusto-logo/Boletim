from django.urls import path

from accounts.views import (
    AccountsLoginView,
    admin_dashboard,
    admin_profile,
    change_password,
    home,
    logout_view,
    password_change_required,
    professor_create,
    professor_edit,
    professor_list,
    professor_password_reset,
    professor_set_active,
)

app_name = "accounts"

urlpatterns = [
    path("login/", AccountsLoginView.as_view(), name="login"),
    path("logout/", logout_view, name="logout"),
    path(
        "accounts/password/change/required/",
        password_change_required,
        name="password_change_required",
    ),
    path("accounts/password/change/", change_password, name="password_change"),
    path("accounts/profile/", admin_profile, name="admin_profile"),
    path("manage/", admin_dashboard, name="admin_dashboard"),
    path("manage/professors/", professor_list, name="professor_list"),
    path("manage/professors/new/", professor_create, name="professor_create"),
    path("manage/professors/<int:professor_id>/", professor_edit, name="professor_edit"),
    path(
        "manage/professors/<int:professor_id>/password/",
        professor_password_reset,
        name="professor_password_reset",
    ),
    path(
        "manage/professors/<int:professor_id>/<str:active>/",
        professor_set_active,
        name="professor_set_active",
    ),
    path("", home, name="home"),
]
