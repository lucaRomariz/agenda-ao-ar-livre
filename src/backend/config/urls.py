from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from agenda import organizer, views

urlpatterns = [
    path('meus-encontros/', organizer.meetings, name='meetings'),
    path('meus-encontros/novo/', organizer.edit, name='new'),
    path('meus-encontros/<int:pk>/editar/', organizer.edit, name='edit'),
    path('meus-encontros/<int:pk>/cancelar/', organizer.cancel, name='cancel'),
    path('meus-encontros/<int:pk>/excluir/', organizer.delete_draft, name='delete_draft'),
    path('', views.index, name='index'),
    path('atividades/<int:pk>/', views.detail, name='detail'),
    path('accounts/login/', LoginView.as_view(template_name='agenda/form.html'), name='login'),
    path('sair/', LogoutView.as_view(next_page='/'), name='logout'),
    path('cadastro/', views.signup, name='signup'),
    path('inscricoes/', views.registrations, name='registrations'),
    path('atividades/<int:pk>/inscricao/', views.register, name='register'),
    path('relatorio/', views.report, name='report'),
    path('api/v1/atividades/<int:pk>/', views.activity_json),
    path('api/v1/atividades/<int:pk>/previsao/', views.activity_json, {'weather': True}),
    path('admin/', admin.site.urls),
    path('health/', views.health, name='health'),
    path('api/v1/atividades/', views.activities, name='activities'),
]
