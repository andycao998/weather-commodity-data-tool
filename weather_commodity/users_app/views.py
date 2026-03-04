from django.shortcuts import render, redirect
from django.contrib.auth import logout, login as auth_login, get_user_model
from django.contrib.auth.decorators import login_required
from users_app.forms.register_form import CustomRegisterForm
from users_app.forms.login_form import CustomLoginForm
from django.contrib.auth.views import PasswordResetView
from django.urls import reverse_lazy
from users_app.models import SavedSearches
from django.http import JsonResponse
from urllib.parse import urlparse, parse_qs
# Create your views here.

def login(request):
    request_method = request.method 
    if request_method != "POST":
        login_form = CustomLoginForm()
    else:
        login_form = CustomLoginForm(data=request.POST)
        if login_form.is_valid():
            try:
                auth_login(request, login_form.get_user())
                return redirect('/')
            except Exception as e:
                print(f"Unable to authenticate login: {e}")
        else:
            print("Login form invalid")
            
    return render(request, "registration/login.html" , {"login_form": login_form})

def register(request):
    request_method = request.method

    if request_method != "POST":
        register_form = CustomRegisterForm()
    else:
        register_form = CustomRegisterForm(request.POST)
        if register_form.is_valid():
            register_form.save() 

            return redirect("/login/")
        
    return render(request, "registration/register.html" , {"register_form": register_form})

def logOut(request):
    logout(request)
    return redirect('/login/')

@login_required
def edit_profile(request):
    if request.method == "POST":
        user = request.user
        changeEmail = request.POST.get('new_email')
        if not changeEmail:
            messages.error(request, "Please enter an email address.")
        else:
            emailExists = get_user_model().objects.filter(email__iexact = changeEmail).exclude(id = user.id).exists()
            if emailExists:
                messages.error(request, "Email is already in use. Please enter a different one.")
            else:
                user.email = changeEmail
                user.save()
                return redirect("/")
    return render(request, "registration/edit_profile.html")


@login_required
def save_search(request):
    url = request.POST.get('saved_url')

    if url:
        if SavedSearches.objects.filter(user=request.user, saved_url=url).exists():
            return JsonResponse({"status": "failed" ,"message": "Search already saved!"})
        else:
            parsed_url = urlparse(url)
            params = parse_qs(parsed_url.query)

            if 'year' in params and 'commodity' in params:
                SavedSearches.objects.create(user=request.user, saved_url=url, search_year=int(params['year'][0]), search_commodity=params['commodity'][0].title())
                return JsonResponse({"status": "success", "message": "Saved!"})
            else:
                return JsonResponse({"status": "failed","message": "Missing url parameters"})
    else:
        return JsonResponse({"status": "failed" ,"message": "Invalid or missing url"})  
    
class CustomPasswordResetView(PasswordResetView):
    template_name = 'registration/reset_password.html'
    def get_success_url(self):
        return reverse_lazy('reset_password') + '?success=true'
    
