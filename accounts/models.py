from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _


class CustomUserManager(BaseUserManager):
    """Email asosida foydalanuvchi yaratish uchun manager."""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_('Email kiritish majburiy'))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)


class CustomUser(AbstractUser):
    """Platformaning asosiy foydalanuvchi modeli."""

    LEVEL_CHOICES = [
        ('beginner', 'Boshlang\'ich'),
        ('intermediate', 'O\'rta'),
        ('advanced', 'Yuqori'),
    ]

    email = models.EmailField(_('email'), unique=True)
    level = models.CharField(
        max_length=20,
        choices=LEVEL_CHOICES,
        default='beginner',
        verbose_name='Daraja'
    )
    target_band = models.FloatField(
        default=6.5,
        verbose_name='Maqsad band score',
        help_text='IELTS maqsad bali (1.0 - 9.0)'
    )
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        verbose_name='Rasm'
    )
    bio = models.TextField(blank=True, verbose_name='Haqida')
    daily_reminder = models.TimeField(
        blank=True,
        null=True,
        verbose_name='Kunlik eslatma vaqti'
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    objects = CustomUserManager()

    class Meta:
        verbose_name = 'Foydalanuvchi'
        verbose_name_plural = 'Foydalanuvchilar'

    def __str__(self):
        return self.email
