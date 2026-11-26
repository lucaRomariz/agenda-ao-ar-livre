import requests
from datetime import timedelta
from math import isfinite

from django.core.cache import cache
from django.utils import timezone


def forecast(activity):
    day = timezone.localdate(activity.starts_at)
    result = dict(atividade_id=activity.pk, data=day, fonte='Open-Meteo',
                  estado='indisponivel', mensagem='Previsão indisponível para este local.')
    if not timezone.localdate() <= day <= timezone.localdate() + timedelta(days=6):
        return dict(result, estado='fora_do_horizonte', mensagem='O encontro está fora da janela de previsão de sete dias.')
    if activity.latitude is None or activity.longitude is None:
        return result
    key = f'forecast:{activity.latitude}:{activity.longitude}:{day}'
    cached = cache.get(key)
    if cached is None:
        fields = ['temperature_2m_min', 'temperature_2m_max', 'precipitation_probability_max']
        query = dict(latitude=activity.latitude, longitude=activity.longitude,
                               daily=','.join(fields), timezone='America/Sao_Paulo', forecast_days=7)
        try:
            response = requests.get('https://api.open-meteo.com/v1/forecast', params=query, timeout=(2, 3))
            response.raise_for_status()
            payload = response.json()
            if [payload['daily_units'][field] for field in fields] != ['°C', '°C', '%']:
                raise ValueError('Unidades inválidas')
            daily = payload['daily']
            index = daily['time'].index(day.isoformat())
            low, high, rain = (daily[field][index] for field in fields)
            if not all(type(x) in (int, float) and isfinite(x) for x in (low, high, rain)) or low > high or not 0 <= rain <= 100:
                raise ValueError('Dados inválidos')
            cached = dict(estado='disponivel', min_c=low, max_c=high, probabilidade_chuva_pct=rain,
                          mensagem=f'{low} a {high} °C · Probabilidade de chuva de {rain}% no dia.')
        except (OSError, requests.RequestException, ValueError, KeyError, IndexError, TypeError, AttributeError):
            cached = dict(estado=result['estado'], mensagem=result['mensagem'])
        cache.set(key, cached, 1800 if cached['estado'] == 'disponivel' else 60)
    return {**result, **cached}
