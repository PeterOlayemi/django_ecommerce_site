from django import forms

from .models import *

class CheckoutForm(forms.Form):
    phone = forms.CharField(max_length=20)
    street = forms.CharField(max_length=255)
    city = forms.CharField(max_length=100)
    state = forms.CharField(max_length=100)
    country = forms.CharField(max_length=100)

class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['rating', 'review']
        widgets = {
            "review": forms.Textarea(attrs={"rows": 4}),
        }
