# Step 2: UserProfile model — extends Django User with Telegram chat_id
from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    """
    Extended user profile linked 1:1 with Django's built-in User model.
    Stores Telegram chat ID for alert delivery and user preferences.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    telegram_chat_id = models.CharField(max_length=50, blank=True, default='')
    phone_number = models.CharField(max_length=20, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile({self.user.email})"

    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'


def create_user_profile(sender, instance, created, **kwargs):
    """Auto-create UserProfile when a new User is registered."""
    if created:
        UserProfile.objects.create(user=instance)


# Signal to auto-create profile on user creation
from django.db.models.signals import post_save
post_save.connect(create_user_profile, sender=User)
