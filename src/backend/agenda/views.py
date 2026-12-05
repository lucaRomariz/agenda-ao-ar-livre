import csv
from concurrent.futures import ThreadPoolExecutor

from django.conf import settings
from django.db import connection, DatabaseError
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET
from django.core.paginator import Paginator
from django.db.models import Count, F, Q, Sum
from django.shortcuts import get_object_or_404
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import redirect
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import Activity, Registration
from .weather import forecast, outlook


PUBLIC_FIELDS = ('id', 'title', 'city', 'place', 'starts_at', 'capacity', 'description',
                 'cancelled_at', 'cancellation_reason')


def catalogue(request):
    records = Activity.objects.filter(published=True)
    query = request.GET.get('q', '').strip()
    city = request.GET.get('cidade', '').strip()
    if query:
        records = records.filter(Q(title__icontains=query) | Q(description__icontains=query))
    if city:
        records = records.filter(city__iexact=city)
    return records


def with_availability(records):
    return records.annotate(
        remaining=F('capacity') - Count('registrations', filter=Q(registrations__confirmed=True))
    ).order_by('starts_at', 'id')


@require_GET
def detail(request, pk):
    activity = get_object_or_404(with_availability(Activity.objects.filter(published=True)), pk=pk)
    confirmed = request.user.is_authenticated and activity.registrations.filter(user=request.user, confirmed=True).exists()
    weather = None if activity.cancelled_at else forecast(activity)
    return render(request, 'agenda/detail.html', {
        'activity': activity, 'weather': weather, 'outlook': outlook(weather) if weather else None, 'confirmed': confirmed, 'now': timezone.now(),
    })


@require_GET
def activity_json(request, pk, weather=False):
    records = Activity.objects.filter(published=True, pk=pk)
    activity = records.first()
    if activity is None:
        return JsonResponse({'erro': 'Atividade não encontrada.'}, status=404)
    if weather:
        return JsonResponse(forecast(activity))
    return JsonResponse({key: getattr(activity, key) for key in PUBLIC_FIELDS})


@login_required
@require_GET
def report(request):
    records = catalogue(request).filter(organizer=request.user)
    rows = list(records.values('city').annotate(
        total=Count('id'), cancelled=Count('cancelled_at'),
        capacity=Sum('capacity', filter=Q(cancelled_at__isnull=True), default=0),
    ).order_by('city'))
    counts = dict(Registration.objects.filter(activity__in=records, confirmed=True)
                  .values('activity__city').annotate(total=Count('id')).values_list('activity__city', 'total'))
    for row in rows:
        row['confirmed'] = counts.get(row['city'], 0)
    if request.GET.get('formato') == 'csv':
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="atividades.csv"'
        writer = csv.writer(response)
        writer.writerow(['Cidade', 'Encontros', 'Capacidade', 'Inscrições confirmadas', 'Encontros cancelados'])
        for row in rows:
            city = row['city']
            if city.lstrip().startswith(('=', '+', '-', '@')) or city.startswith(('\t', '\r', '\n')):
                city = "'" + city
            writer.writerow([city, row['total'], row['capacity'], row['confirmed'], row['cancelled']])
        return response
    return render(request, 'agenda/report.html', {'rows': rows})


@require_GET
def index(request):
    return render(request, 'agenda/index.html', {
        'activities': with_availability(catalogue(request)), 'now': timezone.now(),
        'cities': Activity.objects.filter(published=True).order_by('city').values_list('city', flat=True).distinct(),
    })


@require_GET
def activities(request):
    records = catalogue(request).values(*PUBLIC_FIELDS)
    try:
        size = int(request.GET.get('page_size', 20))
        number = int(request.GET.get('page', 1))
        if number < 1 or not 1 <= size <= 100:
            raise ValueError
    except ValueError:
        return JsonResponse({'erro': 'Página ou tamanho inválido.'}, status=400)
    pages = Paginator(records, size)
    if number > pages.num_pages:
        return JsonResponse({'erro': 'Página não encontrada.'}, status=404)
    return JsonResponse({'count': pages.count, 'results': list(pages.page(number))})


@require_GET
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
        # Também verifica se a migration da aplicação foi aplicada.
        Activity.objects.exists()
    except DatabaseError:
        return JsonResponse({'status': 'unavailable'}, status=503)
    return JsonResponse({'status': 'ok', 'version': settings.APP_VERSION})



def signup(request):
    form = UserCreationForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('index')
    return render(request, 'agenda/form.html', {'form': form, 'title': 'Criar conta'})


@login_required
@require_POST
@transaction.atomic
def register(request, pk):
    activity = get_object_or_404(Activity.objects.select_for_update(), pk=pk, published=True)
    confirmed = request.POST.get('acao') == 'inscrever'
    existing = activity.registrations.filter(user=request.user).first()
    if request.POST.get('acao') not in ('inscrever', 'cancelar'):
        return HttpResponseBadRequest('Ação inválida.')
    if activity.cancelled_at or activity.starts_at <= timezone.now() or activity.organizer_id == request.user.pk:
        messages.error(request, 'Inscrição indisponível para esta atividade.')
    elif confirmed and not (existing and existing.confirmed) and activity.registrations.filter(confirmed=True).count() >= activity.capacity:
        messages.error(request, 'Todas as vagas estão ocupadas.')
    elif confirmed or existing:
        Registration.objects.update_or_create(activity=activity, user=request.user, defaults={'confirmed': confirmed})
        messages.success(request, 'Inscrição confirmada.' if confirmed else 'Inscrição cancelada.')
    return redirect('detail', pk=pk)


@login_required
def registrations(request):
    rows = Registration.objects.filter(user=request.user).select_related('activity').order_by('activity__starts_at')
    # Consultas independentes em paralelo para evitar somar os tempos de espera.
    active = [row for row in rows if not row.activity.cancelled_at]
    activities = [row.activity for row in active]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for row, weather in zip(active, pool.map(forecast, activities)):
            row.weather = weather
            row.outlook = outlook(weather)
    return render(request, 'agenda/registrations.html', {'rows': rows})
