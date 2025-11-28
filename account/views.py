from django.shortcuts import render, redirect
from django.contrib.sites.shortcuts import get_current_site
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth.models import User
from django.core.mail import EmailMessage
from django.urls import reverse_lazy
from django.views import generic
from .forms import CustomUserCreationForm
from .token import account_activation_token
from django.contrib import messages
from django.contrib.auth.decorators import login_required

# Create your views here.

class RegisterView(generic.CreateView):
    form_class = CustomUserCreationForm
    template_name = 'account/signup.html'
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        user = form.save(commit=False)
        user.is_active = False
        user.save()

        current_site = get_current_site(self.request)
        subject = 'Cartify: Activate your account'
        message = render_to_string('account/mail/account_activation_email.html', {
            'user': user,
            'domain': current_site.domain,
            'uid': urlsafe_base64_encode(force_bytes(user.pk)),
            'token': account_activation_token.make_token(user),
            'protocol': 'https' if self.request.is_secure() else 'http',
        })

        email = EmailMessage(subject, message, to=[user.email])
        email.send()

        messages.info(self.request, 'Verification email has been sent. Please check your inbox.')
        return redirect('login')

def activate(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and account_activation_token.check_token(user, token):
        user.is_active = True
        user.save()
        messages.success(request, 'Your email has been verified successfully!')
        return redirect('login')
    else:
        messages.error(request, 'Verification link is invalid or expired.')
        return redirect('login')

@login_required
def profile_view(request):
    user = request.user

    context = {
        "username": user.username,
        "email": user.email,
    }

    return render(request, "account/profile.html", context)
