from django import forms

from .models import Activity


class ActivityForm(forms.ModelForm):
    class Meta:
        model = Activity
        fields = ('title', 'description', 'city', 'place', 'latitude', 'longitude',
                  'starts_at', 'capacity', 'published')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'starts_at': forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}),
        }
        labels = {'starts_at': 'Início (horário de Brasília)', 'published': 'Publicar no catálogo'}
        help_texts = {
            'latitude': 'Para mostrar a previsão, preencha as duas coordenadas em graus decimais.',
            'published': 'Desmarcado salva um rascunho. Após publicar, use o cancelamento para retirar o encontro.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.published:
            self.fields['published'].disabled = True
        if self.instance.pk and self.instance.registrations.exists():
            for name in ('place', 'city', 'latitude', 'longitude', 'starts_at'):
                self.fields[name].disabled = True
            self.fields['place'].help_text = 'Local e horário ficam fixos após a primeira inscrição.'


class CancellationForm(forms.Form):
    reason = forms.CharField(label='Motivo público', min_length=10, max_length=500,
                             widget=forms.Textarea(attrs={'rows': 4}),
                             help_text='Escreva de 10 a 500 caracteres. O motivo aparecerá para os participantes.')
