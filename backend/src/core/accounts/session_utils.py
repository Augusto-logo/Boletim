from django.contrib.sessions.models import Session


def invalidate_user_sessions(user):
    session_keys = list(user.account_sessions.values_list("session_key", flat=True))
    Session.objects.filter(session_key__in=session_keys).delete()
    user.account_sessions.all().delete()
