from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone
from agenda.models import Activity


class Command(BaseCommand):
    help = 'Cria um encontro fictício para a demonstração local.'

    def handle(self, *args, **options):
        activity, created = Activity.objects.get_or_create(
            title='Passeio demonstrativo no Ibirapuera', city='São Paulo',
            defaults=dict(place='Parque Ibirapuera', starts_at=timezone.now() + timedelta(days=1),
                          capacity=12, latitude=-23.5874, longitude=-46.6576, published=True,
                          description='Encontro fictício para demonstrar a Agenda ao Ar Livre.'))
        self.stdout.write(f'Atividade {activity.pk}: {"criada" if created else "já cadastrada"}.')
