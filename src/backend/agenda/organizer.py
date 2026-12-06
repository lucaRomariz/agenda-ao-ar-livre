from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .forms import ActivityForm, CancellationForm
from .models import Activity
from .views import with_availability


@login_required
def meetings(request):
    activities = with_availability(request.user.organized_activities.all())
    return render(request, 'agenda/meetings.html', {'activities': activities, 'now': timezone.now()})


@login_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def edit(request, pk=None):
    activity = Activity(organizer=request.user)
    if pk is not None:
        activity = get_object_or_404(Activity.objects.select_for_update(), organizer=request.user, pk=pk)
        if activity.cancelled_at or (activity.published and activity.starts_at <= timezone.now()):
            messages.error(request, 'Este encontro já foi encerrado.')
            return redirect('meetings')
    form = ActivityForm(request.POST if request.method == 'POST' else None, instance=activity)
    if form.is_valid():
        form.save()
        messages.success(request, 'Encontro salvo no catálogo.' if activity.published else 'Rascunho salvo.')
        return redirect('meetings')
    return render(request, 'agenda/manage.html', {
        'title': 'Editar encontro' if pk else 'Novo encontro', 'form': form, 'action': 'Salvar encontro',
    })


@login_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def cancel(request, pk):
    activity = get_object_or_404(Activity.objects.select_for_update(), organizer=request.user, pk=pk, published=True)
    if activity.cancelled_at or activity.starts_at <= timezone.now():
        messages.info(request, 'Este encontro já foi encerrado.')
        return redirect('meetings')
    form = CancellationForm(request.POST if request.method == 'POST' else None)
    if form.is_valid():
        activity.cancelled_at = timezone.now()
        activity.cancellation_reason = form.cleaned_data['reason']
        activity.save(update_fields=['cancelled_at', 'cancellation_reason'])
        activity.registrations.filter(confirmed=True).update(confirmed=False, cancelled_by_event=True)
        messages.success(request, 'Encontro cancelado. O motivo já aparece em Minhas inscrições.')
        return redirect('meetings')
    return render(request, 'agenda/manage.html', {
        'title': 'Cancelar encontro', 'activity': activity, 'form': form, 'action': 'Confirmar cancelamento',
        'warning': 'O cancelamento é definitivo e cancela todas as inscrições confirmadas.',
    })


@login_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def delete_draft(request, pk):
    activity = get_object_or_404(Activity.objects.select_for_update(), organizer=request.user, pk=pk, published=False)
    if activity.registrations.exists():
        messages.error(request, 'Este encontro tem histórico de inscrições e deve ser preservado.')
        return redirect('meetings')
    if request.method == 'POST':
        activity.delete()
        messages.success(request, 'Rascunho excluído.')
        return redirect('meetings')
    return render(request, 'agenda/manage.html', {
        'title': 'Excluir rascunho', 'activity': activity, 'action': 'Confirmar exclusão',
        'warning': 'A exclusão do rascunho é definitiva.',
    })
