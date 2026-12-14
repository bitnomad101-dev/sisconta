from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField('Teléfono', max_length=50, blank=True)
    position = models.CharField('Cargo', max_length=120, blank=True)
    language = models.CharField('Idioma', max_length=10, default='es')

    class Meta:
        verbose_name = 'Perfil de usuario'
        verbose_name_plural = 'Perfiles de usuario'

    def __str__(self):
        return str(self.user)
