from django.core.validators import MaxValueValidator, MinValueValidator
from django.core.exceptions import ValidationError
from django.db import connection, models
from django.db.models.signals import pre_delete
from django.dispatch import receiver
from django.utils import timezone


class Activity(models.Model):
    title = models.CharField('título', max_length=160)
    city = models.CharField('cidade', max_length=120)
    place = models.CharField('local', max_length=180)
    starts_at = models.DateTimeField('início')
    capacity = models.PositiveIntegerField('capacidade', validators=[MinValueValidator(1)])
    description = models.TextField('descrição', blank=True)
    published = models.BooleanField('publicada', default=False)

    # Coordenadas opcionais preservam as atividades da primeira migração.
    latitude = models.DecimalField(max_digits=8, decimal_places=5, null=True, blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.DecimalField(max_digits=8, decimal_places=5, null=True, blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)])
    organizer = models.ForeignKey('auth.User', null=True, blank=True, on_delete=models.PROTECT,
                                  related_name='organized_activities')
    cancelled_at = models.DateTimeField('cancelada em', null=True, editable=False)
    cancellation_reason = models.CharField('motivo do cancelamento', max_length=500, blank=True, editable=False)

    class Meta:
        ordering = ['starts_at', 'id']
        verbose_name = 'atividade'
        verbose_name_plural = 'atividades'
        constraints = [models.CheckConstraint(condition=models.Q(capacity__gte=1), name='activity_capacity_positive')]

    def __str__(self):
        return self.title

    def clean(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValidationError('Informe as duas coordenadas ou deixe ambas em branco.')
        if self.published and self.starts_at and self.starts_at <= timezone.now():
            raise ValidationError('Para publicar, escolha uma data e hora futuras.')
        if self._state.adding:
            return
        records = Activity.objects.all()
        if connection.in_atomic_block:
            records = records.select_for_update()
        previous = records.filter(pk=self.pk).first()
        if previous is None or previous.cancelled_at or (previous.published and previous.starts_at <= timezone.now()):
            raise ValidationError('Este encontro já foi encerrado ou removido.')
        if previous.published and not self.published:
            raise ValidationError('Para retirar um encontro publicado, use Cancelar encontro.')
        confirmed = self.registrations.filter(confirmed=True).count()
        if self.capacity is not None and self.capacity < confirmed:
            raise ValidationError({'capacity': f'Já há {confirmed} inscrições confirmadas. Mantenha pelo menos {confirmed} vagas.'})
        fixed = ('place', 'city', 'latitude', 'longitude', 'starts_at', 'organizer_id')
        if self.registrations.exists() and any(getattr(self, key) != getattr(previous, key) for key in fixed):
            raise ValidationError('Com histórico de inscrições, preserve o local, o horário e o organizador.')


@receiver(pre_delete, sender=Activity)
def protect_published_activity(sender, instance, using, **kwargs):
    current = sender.objects.using(using).select_for_update().get(pk=instance.pk)
    if current.published:
        raise models.ProtectedError('Encontros publicados devem ser cancelados.', [current])


class Registration(models.Model):
    activity = models.ForeignKey(Activity, on_delete=models.PROTECT, related_name='registrations')
    user = models.ForeignKey('auth.User', on_delete=models.PROTECT)
    confirmed = models.BooleanField(default=True)
    cancelled_by_event = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['activity', 'user'], name='unique_activity_user')]
