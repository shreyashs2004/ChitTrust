from django.conf import settings
from django.core.mail import send_mail
from django.shortcuts import redirect
from django.contrib import messages
from django.utils import timezone

from .models import Notification, UserSubscription


def notify_user(user, title, message, sender=None, app_name='ChitTrust Pro'):

    Notification.objects.create(
        user=user,
        title=title,
        message=message,
        is_read=False
    )

    sender_name = 'System'

    if sender:
        sender_name = sender.username

    email_body = f"""
Application: {app_name}

From: {sender_name}

Message:
{message}
"""

    if user.email:
        send_mail(
            f'{app_name} - {title}',
            email_body,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=True
        )


def has_active_subscription(profile):

    return UserSubscription.objects.filter(
        profile=profile,
        active=True,
        end_date__gte=timezone.now()
    ).exists()


def subscription_required(view_func):

    def wrapper(request, *args, **kwargs):

        profile = request.user.profile

        if not has_active_subscription(profile):

            messages.error(
                request,
                'Your subscription expired. Please renew your plan.'
            )

            return redirect('subscription_plans')

        return view_func(request, *args, **kwargs)

    return wrapper