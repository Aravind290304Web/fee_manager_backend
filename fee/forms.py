from django import forms

class StudentLoginForm(forms.Form):
    class_no = forms.CharField(max_length=10, label='Class ID')
    password = forms.CharField(max_length=100, widget=forms.PasswordInput(), label='Password')