from django import forms
from .models import ClientProfile, CustomUser, normalize_phone

INPUT = "w-full rounded-lg border border-gray-300 px-3 py-2 focus:ring-2 focus:ring-green-500"


class StyledMixin:
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for f in self.fields.values():
            f.widget.attrs.setdefault("class", INPUT)


class StaffCreateForm(StyledMixin, forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = CustomUser
        fields = ["username", "first_name", "last_name", "password"]

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        user.role = CustomUser.Role.STAFF
        if commit:
            user.save()
        return user


class ClientRegisterForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = ClientProfile
        fields = ["full_name", "client_type", "business_name", "phone_number",
                  "estate_zone", "specific_location_description", "monthly_fee"]
        widgets = {"specific_location_description": forms.Textarea(attrs={"rows": 3})}

    def clean_phone_number(self):
        phone = normalize_phone(self.cleaned_data["phone_number"])
        if len(phone) != 13:
            raise forms.ValidationError("Enter a valid Kenyan number e.g. 0712 345 678")
        return phone
