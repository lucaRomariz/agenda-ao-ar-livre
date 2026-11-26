from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Activity(models.Model):
    title = models.CharField('título', max_length=160)
    city = models.CharField('cidade', max_length=120)
    place = models.CharField('local', max_length=180)
    starts_at = models.DateTimeField('início')
    capacity = models.PositiveIntegerField('capacidade', validators=[MinValueValidator(1)])
    description = models.TextField('descrição', blank=True)
    published = models.BooleanField('publicada', default=False)

    class Meta:
        ordering = ['starts_at', 'id']
        verbose_name = 'atividade'
        verbose_name_plural = 'atividades'
        constraints = [models.CheckConstraint(condition=models.Q(capacity__gte=1), name='activity_capacity_positive')]

    def __str__(self):
        return self.title

    # Coordenadas opcionais preservam as atividades da primeira migração.
    latitude = models.DecimalField(max_digits=8, decimal_places=5, null=True, blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.DecimalField(max_digits=8, decimal_places=5, null=True, blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)])
    organizer = models.ForeignKey('auth.User', null=True, blank=True, on_delete=models.PROTECT,
                                  related_name='organized_activities')


class Registration(models.Model):
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    confirmed = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['activity', 'user'], name='unique_activity_user')]
