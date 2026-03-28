from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import datetime

class UserOTP(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    otp_code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_valid(self):
        # Le code expire après 10 minutes pour la sécurité
        expiration_time = self.created_at + datetime.timedelta(minutes=10)
        return timezone.now() < expiration_time

    def __str__(self):
        return f"OTP pour {self.user.username}"