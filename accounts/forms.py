from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import CustomUser


class BootstrapFormMixin:
    """Barcha form maydonlariga Bootstrap class qo'shadi."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-check-input'
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'form-select'
            elif isinstance(field.widget, forms.FileInput):
                field.widget.attrs['class'] = 'form-control'
            else:
                field.widget.attrs['class'] = 'form-control'
            if field.required:
                field.widget.attrs['placeholder'] = field.label or field_name.capitalize()


class RegisterForm(BootstrapFormMixin, UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'password1', 'password2', 'level']


class LoginForm(BootstrapFormMixin, forms.Form):
    email = forms.EmailField(label='Email')
    password = forms.CharField(label='Parol', widget=forms.PasswordInput)


class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'level', 'target_band', 'avatar', 'bio', 'daily_reminder']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
            'daily_reminder': forms.TimeInput(attrs={'type': 'time'}),
            'target_band': forms.NumberInput(attrs={'min': 1, 'max': 9, 'step': 0.5}),
        }
