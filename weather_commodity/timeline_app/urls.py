from django.urls import path
from . import views

urlpatterns = [
<<<<<<< HEAD
    path('', views.timeline, name="timeline"),
    # path('<int:id>/delete/', views.delete_search, name="delete-search"),
=======
    path("timeline/", views.timeline, name="timeline"),
    #path('<int:id>/delete/', views.delete_search, name="delete_search"),
>>>>>>> 0e4234a (Timeline App Initial Backend Code)
]   