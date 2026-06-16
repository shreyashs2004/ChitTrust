from .models import Notification, ChatMessage, Profile


def notification_count(request):

    default_data = {
        'notification_count': 0,
        'unread_notifications': 0,
        'unread_messages': 0,
    }

    if not request.user.is_authenticated:
        return default_data

    try:
        p = Profile.objects.get(user=request.user)
    except Profile.DoesNotExist:
        p = None

    unread_notifications = Notification.objects.filter(
        user=request.user,
        is_read=False
    ).count()

    unread_messages = 0

    if p:
        unread_messages = ChatMessage.objects.filter(
            is_read=False
        ).exclude(
            sender=p
        ).count()

    return {
        # bell badge only notifications, not chat messages
        'notification_count': unread_notifications,
        'unread_notifications': unread_notifications,
        'unread_messages': unread_messages,
    }