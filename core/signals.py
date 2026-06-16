from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings

from .models import Notification


@receiver(post_save, sender=Notification)
def send_notification_email(sender, instance, created, **kwargs):

    if not created:
        return

    user = instance.user

    if not user.email:
        return

    send_mail(
        instance.title,
        instance.message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=True,
    )