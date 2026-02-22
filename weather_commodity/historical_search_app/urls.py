from django.urls import path
from . import views

urlpatterns = [
    path('', views.search, name='search'),
    path('data/', views.data, name='data'),
    path('', views.intro_page, name='intropage'),

]