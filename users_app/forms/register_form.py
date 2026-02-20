from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django import forms 
from users_app.models import CustomUser

class CustomRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    class Meta:
        model = CustomUser
        fields = ('email',)

class CustomChangeForm(UserChangeForm):
    email = forms.EmailField()
    class Meta:
        model = CustomUser
        fields = ('email',)