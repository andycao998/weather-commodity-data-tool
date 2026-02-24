from django.urls import path, reverse_lazy
from . import views
from django.contrib.auth.views import PasswordResetConfirmView, PasswordResetCompleteView


urlpatterns = [
    path('edit_profile/',
        views.edit_profile,
        name = "edit_profile"),
    path('login/', 
        views.login,
        name="login"),
    path('register/', 
        views.register,
        name='register'),
    path('logout/', 
        views.logOut,
        name = "logout"),
    path('reset_password/', 
        views.CustomPasswordResetView.as_view(), 
        name='reset_password'),
    path('reset/<uidb64>/<token>/', 
        PasswordResetConfirmView.as_view(
            template_name='registration/reset_password_confirm.html',
            success_url=reverse_lazy('password_reset_complete')
        ), 
        name='password_reset_confirm'),
    path('reset_password_complete', 
        PasswordResetCompleteView.as_view(
            template_name='registration/reset_password_complete.html'
        ), 
        name='password_reset_complete'),
    path('save_search/',
        views.save_search,
        name='save_search')
]