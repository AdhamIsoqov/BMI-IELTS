from django.urls import path
from . import views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('session/new/', views.session_new, name='session_new'),
    path('session/create/', views.session_create, name='session_create'),
    path('session/<int:id>/part/<int:part_num>/', views.session_part, name='session_part'),
    path('session/<int:id>/transition/<int:next_part>/', views.session_transition, name='session_transition'),
    path('session/<int:id>/upload/', views.session_upload, name='session_upload'),
    path('session/<int:id>/complete/', views.session_complete, name='session_complete'),
    path('session/<int:id>/feedback/', views.session_feedback, name='session_feedback'),
    path('history/', views.history, name='history'),
    path('model-answers/', views.model_answers, name='model_answers'),
]
