from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Complaint, Profile

from .models import (
    Profile,
    ChitGroup,
    Application,
    PaymentRecord,
    Complaint,
    ChatMessage,
    PaymentRequest,
    Rating,
    WithdrawRequest,
    KYCRecord,
)

class RegisterForm(UserCreationForm):

    role = forms.ChoiceField(
        choices=(
            ('MEMBER', 'Member'),
            ('ORGANIZER', 'Organizer'),
        )
    )

    email = forms.EmailField()

    phone = forms.CharField()

    aadhaar = forms.CharField(
        required=False
    )

    location = forms.CharField()

    address = forms.CharField(
        widget=forms.Textarea,
        required=False
    )

    class Meta:
        model = User
        fields = [
            'username',
            'email',
            'password1',
            'password2',
            'role',
            'phone',
            'aadhaar',
            'location',
            'address',
        ]


class ChitForm(forms.ModelForm):

    class Meta:
        model = ChitGroup
        fields = [
            'title',
            'description',
            'location',
            'total_amount',
            'monthly_amount',
            'percentage',
            'duration_months',
            'max_members',
            'required_docs',
            'status',
        ]


class ApplyForm(forms.ModelForm):

    class Meta:
        model = Application
        fields = [
            'name',
            'phone',
            'aadhaar',
            'address',
            'note',
        ]


class PaymentForm(forms.ModelForm):

    class Meta:
        model = PaymentRecord
        fields = [
            'chit',
            'member',
            'month',
            'amount',
            'mode',
            'transaction_id',
            'status',
        ]


class ComplaintForm(forms.ModelForm):

    class Meta:
        model = Complaint
        fields = [
            'against',
            'subject',
            'description',
            'emergency',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        choices = [('', '---------')]

        for p in Profile.objects.all():

            if p.role == 'ADMIN':
                label = 'ChitTrust Support Team'
            else:
                label = f'{p.user.username} - {p.role}'

            choices.append((p.id, label))

        self.fields['against'].choices = choices

        

class ChatForm(forms.ModelForm):

    class Meta:
        model = ChatMessage
        fields = [
            'message',
        ]


class PaymentRequestForm(forms.ModelForm):

    class Meta:
        model = PaymentRequest
        fields = [
            'amount',
            'screenshot',
        ]


class RatingForm(forms.ModelForm):

    class Meta:
        model = Rating
        fields = [
            'stars',
            'review',
        ]


class ProfilePhotoForm(forms.ModelForm):

    class Meta:
        model = Profile
        fields = [
            'profile_photo',
        ]


class WithdrawForm(forms.ModelForm):

    class Meta:
        model = WithdrawRequest
        fields = [
            'amount',
            'bank_name',
            'account_number',
            'ifsc',
            'upi_id',
        ]


class KYCForm(forms.ModelForm):

    class Meta:
        model = KYCRecord

        fields = [
            'aadhaar_image',
            'pan_image',
            'selfie_image'
        ]



class ProfileEditForm(forms.ModelForm):

    username = forms.CharField()

    class Meta:
        model = Profile
        fields = [
            'sangha_name',
            'phone',
            'location',
            'address',
            'profile_photo',
        ]

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user:
            self.fields['username'].initial = self.user.username

    def save(self, commit=True):
        profile = super().save(commit=False)

        if self.user:
            self.user.username = self.cleaned_data['username']
            self.user.save()

        if commit:
            profile.save()

        return profile