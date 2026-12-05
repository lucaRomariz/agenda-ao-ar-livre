import json
import secrets
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from agenda.models import Activity, Registration


class Command(BaseCommand):
    help = 'Prepara encontros e contas fictícias para demonstração local. As senhas são exibidas uma vez.'

    def handle(self, *args, **options):
        User = get_user_model()
        names = ['Ana Martins', 'Bruno Costa', 'Clara Ribeiro', 'Diego Lima', 'Elisa Rocha', 'Felipe Santos']
        accounts = {f'demo_agenda_{i}': name for i, name in enumerate(names)}
        accounts['admin_teste'] = 'Admin Agenda'
        dataset = Path(__file__).resolve().parents[1] / 'meetings.json'
        events = json.loads(dataset.read_text(encoding='utf-8'), parse_float=Decimal)
        users = {}
        passwords = {}
        now = timezone.localtime()

        with transaction.atomic():
            existing = User.objects.filter(username__in=accounts).count()
            if existing == len(accounts):
                self.stdout.write('As contas já existem. Dados, datas e senhas preservados.')
                return
            if existing:
                raise CommandError('Há nomes de demonstração em uso. Use um banco local separado.')

            for username, name in accounts.items():
                first, last = name.split()
                passwords[username] = secrets.token_urlsafe(15)
                create = User.objects.create_superuser if username == 'admin_teste' else User.objects.create_user
                users[username] = create(username=username, first_name=first, last_name=last,
                                         password=passwords[username])

            for event in events:
                day = now + timedelta(days=event.pop('days'))
                starts_at = day.replace(hour=event.pop('hour'), minute=0, second=0, microsecond=0)
                organizer = users[event.pop('organizer')]
                participants = event.pop('participants')
                activity = Activity.objects.create(**event, starts_at=starts_at, organizer=organizer, published=True)
                Registration.objects.bulk_create([
                    Registration(user=users[name], activity=activity) for name in participants
                ])

        self.stdout.write('Demonstração criada. Guarde as senhas locais exibidas abaixo.')
        for username, password in passwords.items():
            self.stdout.write(f'{username}  {password}')
