from django.shortcuts import render,redirect,get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.utils import timezone
from .models import *
from .forms import *
from django.core.mail import send_mail
from django.conf import settings
from django.http import HttpResponse
from reportlab.pdfgen import canvas
import random
from django.db.models import Q, Sum
from django.db.models import Sum
from decimal import Decimal, ROUND_HALF_UP
import razorpay
from django.db import models
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from twilio.rest import Client
import json
from django.views.decorators.csrf import csrf_exempt
import requests
from requests.auth import HTTPBasicAuth
from .utils import notify_user
from decimal import Decimal
from .utils import notify_user, subscription_required, has_active_subscription
from reportlab.lib.pagesizes import A4
import google.generativeai as genai
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.shortcuts import render, redirect
from .models import Notification, Profile




def prof(u):

    profile = Profile.objects.filter(
        user=u
    ).first()

    if profile:
        return profile

    defaults = {
        'role': 'ADMIN' if u.is_superuser else 'MEMBER',
        'phone': '0000000000',
        'location': 'Admin' if u.is_superuser else 'Unknown',
        'address': 'Auto created profile',
    }

    field_names = [
        f.name for f in Profile._meta.fields
    ]

    if 'sangha_name' in field_names:
        defaults['sangha_name'] = u.username

    if 'verified' in field_names:
        defaults['verified'] = True

    if 'is_verified' in field_names:
        defaults['is_verified'] = True

    if 'trust_score' in field_names:
        defaults['trust_score'] = 70

    profile = Profile.objects.create(
        user=u,
        **defaults
    )

    return profile

def home(request):
    return render(request,'home.html',{'chits':ChitGroup.objects.filter(status='OPEN')[:6]})


def send_phone_otp(phone, otp):

    client = Client(
        settings.TWILIO_ACCOUNT_SID,
        settings.TWILIO_AUTH_TOKEN
    )

    client.messages.create(
        body=f'Your ChitTrust OTP is {otp}',
        from_=settings.TWILIO_PHONE_NUMBER,
        to=phone
    )


def register(request):

    ref = request.GET.get('ref')

    if ref:
        request.session['register_ref'] = ref

    if request.method == 'POST':

        f = RegisterForm(request.POST)

        if f.is_valid():

            username = f.cleaned_data.get('username')
            email = f.cleaned_data.get('email')
            phone = f.cleaned_data.get('phone').strip()

            if User.objects.filter(username=username).exists():
                messages.error(request, 'This username is already taken')
                return redirect('register')

            if User.objects.filter(email=email).exists():
                messages.error(request, 'This email is already registered')
                return redirect('register')

            if not phone.isdigit():
                messages.error(request, 'Phone number must contain only digits')
                return redirect('register')

            if len(phone) != 10:
                messages.error(request, 'Phone number must be 10 digits')
                return redirect('register')

            if not phone.startswith(('6', '7', '8', '9')):
                messages.error(request, 'Enter a valid Indian mobile number')
                return redirect('register')

            if Profile.objects.filter(phone=phone).exists():
                messages.error(request, 'This phone number is already registered')
                return redirect('register')

            email_otp = str(random.randint(100000, 999999))

            PendingRegisterOTP.objects.filter(
                email=email
            ).delete()

            PendingRegisterOTP.objects.filter(
                phone=phone
            ).delete()

            pending = PendingRegisterOTP.objects.create(
                username=username,
                email=email,
                phone=phone,
                password1=f.cleaned_data.get('password1'),
                role=f.cleaned_data.get('role'),
                aadhaar=f.cleaned_data.get('aadhaar'),
                location=f.cleaned_data.get('location'),
                address=f.cleaned_data.get('address'),
                email_otp=email_otp,
                phone_otp='000000'
            )

            request.session['pending_register_id'] = pending.id

            send_mail(
                'ChitTrust Pro Register OTP',
                f'Your OTP is {email_otp}',
                settings.DEFAULT_FROM_EMAIL,
                [email],
                fail_silently=False
            )

            messages.success(
                request,
                'OTP sent to your email. Please verify to create account.'
            )

            return redirect('verify_register_otp')

    else:

        f = RegisterForm()

    return render(
        request,
        'form.html',
        {
            'form': f,
            'title': 'Register'
        }
    )

@login_required
def dashboard(request):

    # SUPER ADMIN
    if request.user.is_superuser:
        return redirect('admin_dashboard')

    p = prof(request.user)

    # ORGANIZER
    if p.role == 'ORGANIZER':

        chits = ChitGroup.objects.filter(
            organizer=p
        )

        apps = Application.objects.filter(
            chit__organizer=p
        )

        payments = PaymentRecord.objects.filter(
            chit__organizer=p
        )

        total_earnings = 0

        for pay in payments:
            if pay.status == 'VERIFIED':
                total_earnings += pay.amount

        return render(
            request,
            'organizer_dashboard.html',
            {
                'p': p,
                'chits': chits,
                'apps': apps,
                'payments': payments,
                'total_earnings': total_earnings,
            }
        )

    # MEMBER
    apps = Application.objects.filter(
        member=p
    )

    rooms = ChatRoom.objects.filter(
        models.Q(member=p) |
        models.Q(organizer=p)
    )

    return render(
        request,
        'member_dashboard.html',
        {
            'p': p,
            'apps': apps,
            'rooms': rooms,
        }
    )

@login_required
def chits(request):

    q = request.GET.get('q', '')
    loc = request.GET.get('loc', '')

    qs = ChitGroup.objects.filter(
        status='OPEN'
    )

    if q:

        qs = qs.filter(
            Q(title__icontains=q) |
            Q(organizer__user__username__icontains=q) |
            Q(location__icontains=q)
        )

    if loc:

        qs = qs.filter(
            location__icontains=loc
        )

    qs = qs.order_by(
        '-created_at'
    )

    return render(
        request,
        'chits.html',
        {
            'chits': qs,
            'q': q,
            'loc': loc
        }
    )

@login_required
def create_chit(request):
    p=prof(request.user)
    if p.role!='ORGANIZER': messages.error(request,'Only organizer can create chit'); return redirect('dashboard')
    if request.method=='POST':
        f=ChitForm(request.POST)
        if f.is_valid():
            c=f.save(commit=False); c.organizer=p; c.save(); messages.success(request,'Chit created'); return redirect('dashboard')
    else: f=ChitForm()
    return render(request,'form.html',{'form':f,'title':'Create Chit'})

@login_required
def chit_detail(request,id):
    c=get_object_or_404(ChitGroup,id=id)
    return render(request,'chit_detail.html',{'chit':c})

@login_required
def apply_chit(request, id):

    p = prof(request.user)

    c = get_object_or_404(
        ChitGroup,
        id=id
    )

    if p.role != 'MEMBER':

        messages.error(
            request,
            'Only member can apply'
        )

        return redirect(
            'chit_detail',
            id=id
        )

    if Application.objects.filter(
        chit=c,
        member=p
    ).exists():

        messages.warning(
            request,
            'Already applied'
        )

        return redirect('dashboard')

    if request.method == 'POST':

        f = ApplyForm(request.POST)

        if f.is_valid():

            a = f.save(commit=False)

            a.chit = c
            a.member = p

            a.save()

            notify_user(
                c.organizer,
                'New Chit Application',
                f'{p.user.username} applied for {c.title}. Phone: {a.phone}',
                sender=p
            )

            notify_user(
                p,
                'Application Submitted',
                f'Your application for {c.title} has been submitted successfully.',
                sender=c.organizer
            )

            messages.success(
                request,
                'Applied successfully'
            )

            return redirect('dashboard')

    else:

        f = ApplyForm(
            initial={
                'name': request.user.username,
                'phone': p.phone,
                'aadhaar': p.aadhaar,
                'address': p.address
            }
        )

    return render(
        request,
        'form.html',
        {
            'form': f,
            'title': 'Apply Chit'
        }
    )


@login_required
def application_action(request, id, action):

    a = get_object_or_404(
        Application,
        id=id
    )

    p = prof(request.user)

    if a.chit.organizer != p and not request.user.is_superuser:

        messages.error(
            request,
            'Not allowed'
        )

        return redirect('dashboard')

    if action == 'accept':

        a.status = 'ACCEPTED'

        ChatRoom.objects.get_or_create(
            chit=a.chit,
            organizer=a.chit.organizer,
            member=a.member
        )

        notify_user(
            a.member,
            'Application Accepted',
            f'Your application for {a.chit.title} was accepted.',
            sender=p
        )

    elif action == 'reject':

        a.status = 'REJECTED'

        notify_user(
            a.member,
            'Application Rejected',
            f'Your application for {a.chit.title} was rejected.',
            sender=p
        )

    a.save()

    return redirect('dashboard')


@login_required
def payments(request):
    p=prof(request.user)
    qs=PaymentRecord.objects.all() if request.user.is_superuser else PaymentRecord.objects.filter(Q(member=p)|Q(chit__organizer=p))
    return render(request,'payments.html',{'payments':qs.order_by('-created_at')})

@login_required
@subscription_required
def create_payment(request):

    organizer = prof(request.user)

    if organizer.role != 'ORGANIZER':
        return redirect('dashboard')

    if request.method == 'POST':

        form = PaymentForm(request.POST)

        if form.is_valid():

            pay = form.save(commit=False)

            pay.status = 'PENDING'

            pay.save()

            notify_user(
                pay.member.user,
                'Payment Added',
                f'₹{pay.amount} payment record added. Please pay from your wallet.',
                sender=organizer.user
            )

            messages.success(
                request,
                'Payment record created. Member must pay from wallet.'
            )

            return redirect('payments')

    else:

        form = PaymentForm()

    return render(
        request,
        'form.html',
        {
            'form': form,
            'title': 'Create Payment'
        }
    )


@login_required
def payment_action(request, id, action):

    pay = get_object_or_404(
        PaymentRecord,
        id=id
    )

    p = prof(request.user)

    wallet, created = Wallet.objects.get_or_create(
        profile=p
    )

    if action == 'paid' and pay.member == p:

        if pay.status != 'PENDING':
            messages.warning(request, 'This payment is already processed.')
            return redirect('payments')

        if pay.amount > wallet.balance:
            messages.error(
                request,
                f'Insufficient wallet balance. Your balance is ₹{wallet.balance}'
            )
            return redirect('payments')

        wallet.balance = (
            wallet.balance - pay.amount
        ).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP
        )
        wallet.save()

        pay.status = 'PAID'
        pay.paid_at = timezone.now()
        pay.save()

        WalletTransaction.objects.create(
            wallet=wallet,
            amount=pay.amount,
            transaction_type='DEBIT',
            note=f'Paid ₹{pay.amount} for {pay.chit.title}'
        )

        notify_user(
            pay.member.user,
            'Payment Paid',
            f'₹{pay.amount} paid for {pay.chit.title}. Waiting for organizer verification.',
            sender=p.user
        )

        notify_user(
            pay.chit.organizer.user,
            'Payment Paid',
            f'{p.user.username} paid ₹{pay.amount} for {pay.chit.title}. Please verify.',
            sender=p.user
        )

        messages.success(
            request,
            'Payment marked paid. Waiting for organizer verification.'
        )

        return redirect('payments')

    if action == 'verify' and pay.chit.organizer == p:

        if pay.status != 'PAID':
            messages.error(
                request,
                'Only PAID payments can be verified.'
            )
            return redirect('payments')

        organizer_wallet, created = Wallet.objects.get_or_create(
            profile=pay.chit.organizer
        )

        organizer_wallet.balance = (
            organizer_wallet.balance + pay.amount
        ).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP
        )
        organizer_wallet.save()

        pay.status = 'VERIFIED'
        pay.save()

        WalletTransaction.objects.create(
            wallet=organizer_wallet,
            amount=pay.amount,
            transaction_type='CREDIT',
            note=f'Verified payment received from {pay.member.user.username}'
        )

        notify_user(
            pay.member.user,
            'Payment Verified',
            f'₹{pay.amount} verified by organizer.',
            sender=p.user
        )

        messages.success(
            request,
            'Payment verified and organizer wallet updated.'
        )

        return redirect('payments')

    messages.error(request, 'Invalid payment action.')
    return redirect('payments')


@login_required
def complaints(request):
    p=prof(request.user)
    qs=Complaint.objects.all() if request.user.is_superuser else Complaint.objects.filter(Q(by=p)|Q(against=p))
    return render(request,'complaints.html',{'complaints':qs.order_by('-created_at')})

@login_required
def create_complaint(request):

    p = prof(request.user)

    if request.method == 'POST':

        f = ComplaintForm(request.POST)

        if f.is_valid():

            c = f.save(commit=False)

            c.by = p

            c.save()

            # User notification
            notify_user(
                p.user,
                'Complaint Submitted',
                f'Your complaint "{c.subject}" has been submitted successfully.',
                sender=p.user
            )

            # Admin notification
            admins = Profile.objects.filter(role='ADMIN')

            for admin in admins:

                notify_user(
                    admin.user,
                    'New Complaint Submitted',
                    f'{p.user.username} submitted a complaint: {c.subject}',
                    sender=p.user
                )

            # Against user notification
            if c.against:

                notify_user(
                    c.against.user,
                    'New Complaint Received',
                    f'{p.user.username} submitted a complaint: {c.subject}',
                    sender=p.user
                )

            messages.success(
                request,
                'Complaint submitted'
            )

            return redirect(
                'complaints'
            )

    else:

        f = ComplaintForm()

    return render(
        request,
        'form.html',
        {
            'form': f,
            'title': 'Submit Complaint / Help'
        }
    )


@login_required
def notifications(request):

    notifications_list = Notification.objects.filter(
        user=request.user
    ).order_by('-created_at')

    Notification.objects.filter(
        user=request.user,
        is_read=False
    ).update(is_read=True)

    return render(
        request,
        'notifications.html',
        {
            'notifications': notifications_list
        }
    )



@login_required
def chat(request, id):

    room = get_object_or_404(
        ChatRoom,
        id=id
    )

    p = prof(request.user)

    if p not in [room.member, room.organizer] and not request.user.is_superuser:
        return redirect('dashboard')

    if request.method == 'POST':

        message = request.POST.get(
            'message',
            ''
        )

        attachment = request.FILES.get(
            'attachment'
        )

        ChatMessage.objects.create(
            room=room,
            sender=p,
            message=message,
            file=attachment
        )

        if p == room.member:
            receiver = room.organizer
        else:
            receiver = room.member

        notify_user(
            receiver.user,
            'New Chat Message',
            f'{message if message else "Sent an attachment"}',
            sender=p.user
        )

        return redirect(
            'chat',
            id=id
        )

    msgs = room.messages.all().order_by(
        'created_at'
    )

    msgs.exclude(
        sender=p
    ).update(
        is_read=True
    )

    return render(
        request,
        'chat.html',
        {
            'room': room,
            'msgs': msgs
        }
    )

@login_required
def ai(request):

    answer = None
    question = None

    if request.method == 'POST':

        question = request.POST.get('question')

        p = prof(request.user)

        try:

            genai.configure(
                api_key=settings.GEMINI_API_KEY
            )

            model = genai.GenerativeModel(
                "models/gemini-2.5-flash-lite"
            )

            prompt = (
                "You are ChitTrust Pro AI Assistant. "
                "Talk like a real intelligent assistant similar to ChatGPT. "
                "Give detailed, natural, human-like responses. "
                "Answer professionally and conversationally. "
                "Do not use stars. "
                "Do not use markdown symbols. "
                "Do not use bullet points unless absolutely necessary. "
                "Do not introduce yourself every time. "
                "Give comparisons when useful. "
                "Give examples when useful. "
                "Explain concepts clearly. "
                "If the user asks for a table, provide a clean text table. "
                "If the user asks for differences, explain them clearly. "
                "If the user asks for project help, coding help, business help, legal help, finance help, chit fund help, technology help or general knowledge, provide a complete answer. "
                "Keep the conversation natural and intelligent. "
                f"User Role: {p.role}. "
                f"Trust Score: {p.trust_score}. "
                f"Verified: {p.verified}. "
                f"Location: {p.location}. "
                f"Question: {question}"
            )

            response = model.generate_content(prompt)

            answer = response.text

            AIChat.objects.create(
                user=request.user,
                question=question,
                answer=answer
            )

        except Exception as e:

            answer = f"AI error: {str(e)}"

    history = AIChat.objects.filter(
        user=request.user
    )[:30]

    return render(
        request,
        'ai.html',
        {
            'answer': answer,
            'question': question,
            'history': history
        }
    )




@login_required
def wallet(request):
    p = prof(request.user)

    wallet, created = Wallet.objects.get_or_create(
        profile=p
    )

    transactions = WalletTransaction.objects.filter(
        wallet=wallet
    ).order_by('-created_at')

    return render(request, 'wallet.html', {
        'wallet': wallet,
        'transactions': transactions
    })

@login_required
def make_payment(request, organizer_id):

    member = prof(request.user)

    organizer = get_object_or_404(
        Profile,
        id=organizer_id,
        role='ORGANIZER'
    )

    member_wallet, created = Wallet.objects.get_or_create(
        profile=member
    )

    if request.method == 'POST':

        amount = request.POST.get('amount')
        screenshot = request.FILES.get('screenshot')

        if not amount:
            messages.error(request, 'Enter amount')
            return redirect('make_payment', organizer_id=organizer_id)

        amount = Decimal(amount).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP
        )

        if amount <= 0:
            messages.error(request, 'Invalid amount')
            return redirect('make_payment', organizer_id=organizer_id)

        if amount > member_wallet.balance:
            messages.error(
                request,
                f'Insufficient balance. Your balance is ₹{member_wallet.balance}'
            )
            return redirect('make_payment', organizer_id=organizer_id)

        PaymentRequest.objects.create(
            member=member,
            organizer=organizer,
            amount=amount,
            screenshot=screenshot,
            status='PENDING'
        )

        notify_user(
            organizer.user,
            'New Payment Request',
            f'{member.user.username} requested payment approval for ₹{amount}.',
            sender=member.user
        )

        messages.success(
            request,
            'Payment submitted. Waiting for organizer approval.'
        )

        return redirect('dashboard')

    return render(
        request,
        'make_payment.html',
        {
            'organizer': organizer,
            'wallet': member_wallet
        }
    )


@login_required
def organizer_payment_requests(request):
    organizer = prof(request.user)

    requests = PaymentRequest.objects.filter(
        organizer=organizer
    ).order_by('-created_at')

    return render(request, 'organizer_payment_requests.html', {
        'requests': requests
    })



@login_required
def payment_request_action(request, payment_id, action):

    organizer = prof(request.user)

    payment = get_object_or_404(
        PaymentRequest,
        id=payment_id,
        organizer=organizer
    )

    member_wallet, created = Wallet.objects.get_or_create(
        profile=payment.member
    )

    organizer_wallet, created = Wallet.objects.get_or_create(
        profile=organizer
    )

    if payment.status != 'PENDING':

        messages.warning(
            request,
            'This payment is already processed.'
        )

        return redirect('organizer_payment_requests')

    if action == 'approve':

        if payment.amount > member_wallet.balance:

            payment.status = 'REJECTED'
            payment.save()

            notify_user(
                payment.member.user,
                'Payment Rejected',
                f'Payment rejected. Insufficient balance. Your balance is ₹{member_wallet.balance}.',
                sender=organizer.user
            )

            messages.error(
                request,
                f'Member balance insufficient. Balance: ₹{member_wallet.balance}'
            )

            return redirect('organizer_payment_requests')

        member_wallet.balance = (
            member_wallet.balance - payment.amount
        ).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP
        )

        organizer_wallet.balance = (
            organizer_wallet.balance + payment.amount
        ).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP
        )

        member_wallet.save()
        organizer_wallet.save()

        payment.status = 'APPROVED'
        payment.save()

        WalletTransaction.objects.create(
            wallet=member_wallet,
            amount=payment.amount,
            transaction_type='DEBIT',
            note=f'Paid ₹{payment.amount} to {organizer.user.username}'
        )

        WalletTransaction.objects.create(
            wallet=organizer_wallet,
            amount=payment.amount,
            transaction_type='CREDIT',
            note=f'Received ₹{payment.amount} from {payment.member.user.username}'
        )

        notify_user(
            payment.member.user,
            'Payment Approved',
            f'₹{payment.amount} paid to {organizer.user.username}.',
            sender=organizer.user
        )

        notify_user(
            organizer.user,
            'Payment Received',
            f'₹{payment.amount} received from {payment.member.user.username}.',
            sender=payment.member.user
        )

        messages.success(
            request,
            'Payment approved. Wallet balance updated.'
        )

    elif action == 'reject':

        payment.status = 'REJECTED'
        payment.save()

        notify_user(
            payment.member.user,
            'Payment Rejected',
            'Your payment proof was rejected.',
            sender=organizer.user
        )

        messages.success(
            request,
            'Payment rejected.'
        )

    elif action == 'dispute':

        payment.status = 'DISPUTED'
        payment.save()

        notify_user(
            payment.member.user,
            'Payment Disputed',
            f'Your payment of ₹{payment.amount} is under review. Please contact the organizer.',
            sender=organizer.user
        )

        notify_user(
            organizer.user,
            'Payment Marked Disputed',
            f'Payment from {payment.member.user.username} has been marked as disputed.',
            sender=organizer.user
        )

        messages.warning(
            request,
            'Payment moved to disputed status.'
        )

    else:

        messages.error(
            request,
            'Invalid action.'
        )

    payment.member.update_trust_score()

    return redirect('organizer_payment_requests')



@login_required
def give_rating(request, organizer_id):

    member = prof(request.user)

    organizer = get_object_or_404(
        Profile,
        id=organizer_id
    )

    if request.method == 'POST':

        form = RatingForm(request.POST)

        if form.is_valid():

            rating = form.save(
                commit=False
            )

            rating.organizer = organizer
            rating.member = member

            rating.save()

            organizer.update_rating()

            messages.success(
                request,
                'Rating submitted successfully'
            )

            return redirect('dashboard')

    else:

        form = RatingForm()

    return render(
        request,
        'give_rating.html',
        {
            'form': form,
            'organizer': organizer
        }
    )


@login_required
def organizer_profile(request, organizer_id):
    organizer = get_object_or_404(
        Profile,
        id=organizer_id,
        role='ORGANIZER'
    )

    chits = ChitGroup.objects.filter(
        organizer=organizer
    ).order_by('-created_at')

    ratings = Rating.objects.filter(
        organizer=organizer
    ).order_by('-created_at')

    accepted_members = Application.objects.filter(
        chit__organizer=organizer,
        status='ACCEPTED'
    ).count()

    return render(request, 'organizer_profile.html', {
        'organizer': organizer,
        'chits': chits,
        'ratings': ratings,
        'accepted_members': accepted_members
    })


@login_required
def upload_profile_photo(request):

    p = prof(request.user)

    first_chit = None

    if p.role == 'ORGANIZER':
        first_chit = ChitGroup.objects.filter(
            organizer=p
        ).first()

    if request.method == 'POST':

        request.user.username = request.POST.get(
            'username',
            request.user.username
        )

        request.user.first_name = request.POST.get(
            'name',
            ''
        )

        request.user.save()

        p.sangha_name = request.POST.get(
            'sangha_name',
            ''
        )

        p.phone = request.POST.get(
            'phone',
            p.phone
        )

        p.location = request.POST.get(
            'location',
            p.location
        )

        p.address = request.POST.get(
            'address',
            p.address
        )

        if request.FILES.get('profile_photo'):
          p.profile_photo = request.FILES.get('profile_photo')
        p.save()

        if first_chit:
            first_chit.required_docs = request.POST.get(
                'required_docs',
                first_chit.required_docs
            )

            monthly_amount = request.POST.get('monthly_amount')

            if monthly_amount:
                first_chit.monthly_amount = monthly_amount

            first_chit.save()

        messages.success(
            request,
            'Profile updated successfully.'
        )

        return redirect('upload_profile_photo')

    return render(
        request,
        'upload_profile_photo.html',
        {
            'p': p,
            'first_chit': first_chit
        }
    )


@login_required
def member_profile(request, member_id):

    member = get_object_or_404(
        Profile,
        id=member_id,
        role='MEMBER'
    )

    return render(
        request,
        'member_profile.html',
        {
            'member': member
        }
    )


@login_required
def start_chat(request, profile_id):
    current_profile = prof(request.user)

    other_profile = get_object_or_404(
        Profile,
        id=profile_id
    )

    chit = ChitGroup.objects.filter(
        organizer=current_profile
    ).first()

    if not chit:
        chit = ChitGroup.objects.filter(
            organizer=other_profile
        ).first()

    if not chit:
        messages.error(request, 'No chit found for chat.')
        return redirect('dashboard')

    if current_profile.role == 'ORGANIZER':
        organizer = current_profile
        member = other_profile
    else:
        organizer = other_profile
        member = current_profile

    room, created = ChatRoom.objects.get_or_create(
        chit=chit,
        organizer=organizer,
        member=member
    )

    return redirect('chat', id=room.id)


@login_required
def payment_receipt(request, id):

    pay = get_object_or_404(PaymentRecord, id=id)
    p = prof(request.user)

    if pay.member != p and pay.chit.organizer != p and not request.user.is_superuser:
        return redirect('payments')

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="ChitTrust_Receipt_{pay.id}.pdf"'

    pdf = canvas.Canvas(response)
    width, height = 595, 842

    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(70, 790, "ChitTrust Pro")

    pdf.setFont("Helvetica", 11)
    pdf.drawString(70, 770, "Secure Digital Chit Payment Receipt")

    pdf.line(70, 750, 525, 750)

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(70, 720, "PAYMENT RECEIPT")

    pdf.setFont("Helvetica", 12)

    pdf.drawString(70, 680, f"Receipt No: CTP-{pay.id}")
    pdf.drawString(350, 680, f"Date: {pay.created_at.strftime('%d-%m-%Y')}")

    pdf.drawString(70, 645, f"Member Name: {pay.member.user.username}")
    pdf.drawString(70, 620, f"Chit Name: {pay.chit.title}")
    pdf.drawString(70, 595, f"Organizer: {pay.chit.organizer.user.username}")
    pdf.drawString(70, 570, f"Month: {pay.month}")

    pdf.line(70, 540, 525, 540)

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(70, 510, "Payment Details")

    pdf.setFont("Helvetica", 12)
    pdf.drawString(70, 480, f"Amount Paid: Rs. {pay.amount}")
    pdf.drawString(70, 455, f"Payment Mode: {pay.mode}")
    pdf.drawString(70, 430, f"Transaction ID: {pay.transaction_id or 'N/A'}")
    pdf.drawString(70, 405, f"Payment Status: {pay.status}")

    pdf.line(70, 375, 525, 375)

    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(70, 340, f"Total Amount: Rs. {pay.amount}")

    pdf.setFont("Helvetica", 10)
    pdf.drawString(70, 285, "This is a system-generated receipt from ChitTrust Pro.")
    pdf.drawString(70, 265, "Please keep this receipt for your records.")

    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(70, 220, "Authorized By")
    pdf.drawString(70, 200, "ChitTrust Pro")

    pdf.setFont("Helvetica", 9)
    pdf.drawString(70, 100, "Thank you for using ChitTrust Pro.")
    pdf.drawString(70, 85, "Fraud-safe chit tracking, payments and trust management platform.")

    pdf.showPage()
    pdf.save()

    return response


@login_required
def withdraw_request(request):

    p = prof(request.user)

    wallet, created = Wallet.objects.get_or_create(
        profile=p
    )

    if request.method == 'POST':

        if not getattr(
            settings,
            'RAZORPAYX_ENABLED',
            False
        ):

            messages.warning(
                request,
                'Real bank payout not active yet. RazorpayX approval pending.'
            )

            return redirect('wallet')

        amount = request.POST.get('amount')

        if not amount:
            messages.error(
                request,
                'Enter amount'
            )
            return redirect('withdraw_request')

        amount = Decimal(amount).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP
        )

        if amount <= 0:
            messages.error(
                request,
                'Invalid amount'
            )
            return redirect('withdraw_request')

        if amount > wallet.balance:
            messages.error(
                request,
                'Insufficient wallet balance'
            )
            return redirect('withdraw_request')

        wallet.balance = (
            wallet.balance - amount
        ).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP
        )

        wallet.save()

        wr = WithdrawRequest.objects.create(
            profile=p,
            amount=amount,
            bank_name=request.POST.get(
                'bank_name',
                ''
            ),
            account_number=request.POST.get(
                'account_number',
                ''
            ),
            ifsc=request.POST.get(
                'ifsc',
                ''
            ),
            upi_id=request.POST.get(
                'upi_id',
                ''
            ),
            status='APPROVED'
        )

        try:

            payout_response = send_bank_payout(
                wr.account_number,
                wr.ifsc,
                wr.amount,
                request.user.username
            )

            WalletTransaction.objects.create(
                wallet=wallet,
                amount=amount,
                transaction_type='DEBIT',
                note=f'Withdraw Completed #{wr.id}'
            )

            notify_user(
                p,
                'Withdraw Successful',
                f'₹{amount} withdrawn successfully.',
                sender=p
            )

            messages.success(
                request,
                f'₹{amount} withdrawn successfully'
            )

        except Exception as e:

            wallet.balance = (
                wallet.balance + amount
            ).quantize(
                Decimal('0.01'),
                rounding=ROUND_HALF_UP
            )

            wallet.save()

            wr.status = 'REJECTED'
            wr.save()

            notify_user(
                p,
                'Withdraw Failed',
                f'Withdraw failed: {str(e)}',
                sender=p
            )

            messages.error(
                request,
                f'Withdraw failed: {str(e)}'
            )

        return redirect('wallet')

    return render(
        request,
        'withdraw.html',
        {
            'wallet': wallet
        }
    )


@login_required
def select_winner(request, chit_id):

    chit = get_object_or_404(
        ChitGroup,
        id=chit_id
    )

    p = prof(request.user)

    if chit.organizer != p:
        return redirect('dashboard')

    members = Profile.objects.filter(
        applications__chit=chit,
        applications__status='ACCEPTED'
    )

    if not members.exists():

        messages.error(
            request,
            'No members found'
        )

        return redirect('dashboard')

    winner = random.choice(
        list(members)
    )

    ChitWinner.objects.create(
        chit=chit,
        winner=winner,
        month=timezone.now().strftime('%B %Y'),
        amount=chit.monthly_amount
    )

    notify_user(
    winner,
    'Winner Selected',
    f'Congratulations! You won {chit.title}. Amount: ₹{chit.monthly_amount}',
    sender=p
)

    messages.success(
        request,
        f'{winner.user.username} selected'
    )

    return redirect('dashboard')


@login_required
def approve_withdraw(request, id):

    if not request.user.is_superuser:
        return redirect('dashboard')

    wr = get_object_or_404(
        WithdrawRequest,
        id=id
    )

    wallet = Wallet.objects.get(
        profile=wr.profile
    )

    if wallet.balance >= wr.amount:

        wallet.balance -= wr.amount
        wallet.save()

        WalletTransaction.objects.create(
            wallet=wallet,
            amount=wr.amount,
            transaction_type='DEBIT',
            note='Withdraw Approved'
        )

        wr.status = 'APPROVED'
        wr.save()

        Notification.objects.create(
            user=wr.profile,
            title='Withdraw Approved',
            message=f'₹{wr.amount} withdrawn successfully'
        )

    return redirect('dashboard')


@login_required
def winner_history(request):

    winners = ChitWinner.objects.select_related(
        'winner',
        'chit'
    ).order_by('-selected_at')

    return render(
        request,
        'winner_history.html',
        {
            'winners': winners
        }
    )


@login_required
def analytics(request):

    if not request.user.is_superuser:
        return redirect('dashboard')

    total_users = Profile.objects.count()

    total_chits = ChitGroup.objects.count()

    total_payments = PaymentRecord.objects.filter(
        status='VERIFIED'
    ).aggregate(
        total=Sum('amount')
    )['total'] or 0

    total_winners = ChitWinner.objects.count()

    total_complaints = Complaint.objects.count()

    return render(
        request,
        'analytics.html',
        {
            'total_users': total_users,
            'total_chits': total_chits,
            'total_payments': total_payments,
            'total_winners': total_winners,
            'total_complaints': total_complaints,
        }
    )


@login_required
def withdraw_requests(request):

    if not request.user.is_superuser:
        return redirect('dashboard')

    requests = WithdrawRequest.objects.all().order_by('-created_at')

    return render(
        request,
        'withdraw_requests.html',
        {
            'requests': requests
        }
    )



@login_required
def bank_account(request):

    p = prof(request.user)

    account, created = BankAccount.objects.get_or_create(
        profile=p
    )

    if request.method == 'POST':

        account.account_holder = request.POST.get(
            'account_holder'
        )

        account.bank_name = request.POST.get(
            'bank_name'
        )

        account.account_number = request.POST.get(
            'account_number'
        )

        account.ifsc = request.POST.get(
            'ifsc'
        )

        account.upi_id = request.POST.get(
            'upi_id'
        )

        account.save()

        notify_user(
            p,
            'Bank Account Linked',
            f'Your bank details were saved successfully. Bank: {account.bank_name}, IFSC: {account.ifsc}, UPI: {account.upi_id or "Not added"}',
            sender=p
        )

        messages.success(
            request,
            'Bank details saved'
        )

        return redirect('wallet')

    return render(
        request,
        'bank_account.html',
        {
            'account': account
        }
    )


@csrf_exempt
@login_required
def razorpay_verify(request):

    data = json.loads(request.body)

    client = razorpay.Client(
        auth=(
            settings.RAZORPAY_KEY_ID,
            settings.RAZORPAY_KEY_SECRET
        )
    )

    params_dict = {
        'razorpay_order_id': data.get('razorpay_order_id'),
        'razorpay_payment_id': data.get('razorpay_payment_id'),
        'razorpay_signature': data.get('razorpay_signature')
    }

    try:

        client.utility.verify_payment_signature(
            params_dict
        )

        pay_id = request.session.get(
            'payment_record_id'
        )

        pay = PaymentRecord.objects.get(
            id=pay_id
        )

        pay.status = 'PAID'

        pay.transaction_id = data.get(
            'razorpay_payment_id'
        )

        pay.paid_at = timezone.now()

        pay.save()

        notify_user(
            pay.chit.organizer,
            'Payment Paid',
            f'{pay.member.user.username} paid ₹{pay.amount}. Transaction ID: {pay.transaction_id}',
            sender=pay.member
        )

        notify_user(
            pay.member,
            'Payment Successful',
            f'Your payment of ₹{pay.amount} for {pay.chit.title} is successful. Transaction ID: {pay.transaction_id}',
            sender=pay.chit.organizer
        )

        return JsonResponse({
            'status': 'success'
        })

    except Exception as e:

        return JsonResponse({
            'status': 'failed',
            'error': str(e)
        })

def forgot_password(request):

    if request.method == 'POST':

        email = request.POST.get('email')

        user = User.objects.filter(
            email=email
        ).first()

        if not user:
            messages.error(
                request,
                'Email not found'
            )
            return redirect('forgot_password')

        otp = str(
            random.randint(100000, 999999)
        )

        PasswordResetOTP.objects.create(
            user=user,
            otp=otp
        )

        request.session['reset_user_id'] = user.id

        send_mail(
            'Password Reset OTP',
            f'Your OTP is {otp}',
            settings.EMAIL_HOST_USER,
            [email],
            fail_silently=True
        )

        messages.success(
            request,
            'OTP sent to your email'
        )

        return redirect('verify_reset_otp')

    return render(
        request,
        'forgot_password.html'
    )


def verify_reset_otp(request):

    user_id = request.session.get('reset_user_id')

    if not user_id:
        return redirect('forgot_password')

    user = User.objects.get(
        id=user_id
    )

    if request.method == 'POST':

        otp = request.POST.get('otp')

        record = PasswordResetOTP.objects.filter(
            user=user,
            otp=otp,
            is_used=False
        ).last()

        if not record:
            messages.error(
                request,
                'Invalid OTP'
            )
            return redirect('verify_reset_otp')

        record.is_used = True
        record.save()

        request.session['otp_verified_user_id'] = user.id

        return redirect('reset_new_password')

    return render(
        request,
        'verify_reset_otp.html'
    )


def reset_new_password(request):

    user_id = request.session.get(
        'otp_verified_user_id'
    )

    if not user_id:
        return redirect('forgot_password')

    user = User.objects.get(
        id=user_id
    )

    if request.method == 'POST':

        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')

        if password1 != password2:
            messages.error(
                request,
                'Passwords do not match'
            )
            return redirect('reset_new_password')

        user.password = make_password(password1)
        user.save()

        request.session.pop('reset_user_id', None)
        request.session.pop('otp_verified_user_id', None)

        messages.success(
            request,
            'Password changed successfully'
        )

        return redirect('login')

    return render(
        request,
        'reset_new_password.html'
    )

def otp_login(request):

    if request.method == 'POST':

        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if not user:
            messages.error(
                request,
                'Invalid username or password'
            )
            return redirect('otp_login')

        otp = str(random.randint(100000, 999999))

        LoginOTP.objects.create(
            user=user,
            otp=otp
        )

        request.session['otp_user_id'] = user.id

        send_mail(
            'ChitTrust Pro Login OTP',
            f'Your OTP is {otp}',
            settings.EMAIL_HOST_USER,
            [user.email],
            fail_silently=False
        )

        try:

            profile = Profile.objects.get(
                user=user
            )

            if profile.phone:

                send_phone_otp(
                    profile.phone,
                    otp
                )

        except Exception as e:

            print(
                'SMS Error:',
                e
            )

        messages.success(
            request,
            'OTP sent to email and phone'
        )

        return redirect(
            'verify_otp'
        )

    return render(
        request,
        'otp_login.html'
    )


def verify_otp(request):

    user_id = request.session.get('otp_user_id')

    if not user_id:
        return redirect('otp_login')

    user = User.objects.get(id=user_id)

    if request.method == 'POST':

        otp = request.POST.get('otp')

        record = LoginOTP.objects.filter(
            user=user,
            otp=otp,
            verified=False
        ).last()

        if record:
            record.verified = True
            record.save()

            login(request, user)

            messages.success(request, 'Login successful')
            return redirect('dashboard')

        messages.error(request, 'Invalid OTP')

    return render(request, 'verify_otp.html')



def send_bank_payout(
    account_number,
    ifsc,
    amount,
    name
):

    url = "https://api.razorpay.com/v1/payouts"

    payload = {

        "account_number":
        "YOUR_RAZORPAYX_ACCOUNT",

        "fund_account": {

            "account_type": "bank_account",

            "bank_account": {

                "name": name,

                "ifsc": ifsc,

                "account_number": account_number

            }

        },

        "amount": int(amount * 100),

        "currency": "INR",

        "mode": "IMPS",

        "purpose": "payout"

    }

    response = requests.post(
        url,
        json=payload,
        auth=HTTPBasicAuth(
            settings.RAZORPAYX_KEY_ID,
            settings.RAZORPAYX_KEY_SECRET
        )
    )

    return response.json()



@login_required
def add_money(request):

    if request.method == 'POST':

        amount = request.POST.get('amount')

        if not amount:
            messages.error(request, 'Enter amount')
            return redirect('add_money')

        amount = Decimal(amount).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP
        )

        if amount <= 0:
            messages.error(request, 'Invalid amount')
            return redirect('add_money')

        client = razorpay.Client(
            auth=(
                settings.RAZORPAY_KEY_ID,
                settings.RAZORPAY_KEY_SECRET
            )
        )

        order = client.order.create({
            'amount': int(amount * 100),
            'currency': 'INR',
            'payment_capture': 1
        })

        request.session['wallet_add_amount'] = str(amount)
        request.session['wallet_add_order_id'] = order['id']

        return render(
            request,
            'wallet_add_checkout.html',
            {
                'amount': amount,
                'order': order,
                'razorpay_key': settings.RAZORPAY_KEY_ID
            }
        )

    return render(request, 'add_money.html')


@csrf_exempt
@login_required
def wallet_add_money_verify(request):

    data = json.loads(request.body)

    try:

        client = razorpay.Client(
            auth=(
                settings.RAZORPAY_KEY_ID,
                settings.RAZORPAY_KEY_SECRET
            )
        )

        params_dict = {
            'razorpay_order_id': data.get('razorpay_order_id'),
            'razorpay_payment_id': data.get('razorpay_payment_id'),
            'razorpay_signature': data.get('razorpay_signature')
        }

        client.utility.verify_payment_signature(params_dict)

        amount = Decimal(
            request.session.get(
                'wallet_add_amount',
                '0'
            )
        ).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP
        )

        if amount <= 0:
            return JsonResponse({
                'status': 'failed',
                'error': 'Invalid amount'
            })

        p = prof(request.user)

        wallet, created = Wallet.objects.get_or_create(
            profile=p
        )

        wallet.balance = (
            wallet.balance + amount
        ).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP
        )

        wallet.save()

        WalletTransaction.objects.create(
            wallet=wallet,
            amount=amount,
            transaction_type='CREDIT',
            note=f'Wallet Top-up via Razorpay ₹{amount}. Payment ID: {data.get("razorpay_payment_id")}'
        )

        notify_user(
            p.user,
            'Wallet Credited',
            f'₹{amount} added to your wallet successfully.',
            sender=p.user
        )

        request.session.pop(
            'wallet_add_amount',
            None
        )

        request.session.pop(
            'wallet_add_order_id',
            None
        )

        return JsonResponse({
            'status': 'success'
        })

    except Exception as e:

        return JsonResponse({
            'status': 'failed',
            'error': str(e)
        })
    


@login_required
def subscription_plans(request):

    p = prof(request.user)

    plans = SubscriptionPlan.objects.filter(
        role=p.role
    ).exclude(
        plan_type='FREE'
    )

    return render(
        request,
        'subscription_plans.html',
        {
            'plans': plans
        }
    )


@login_required
def buy_subscription(request, plan_id):

    p = prof(request.user)

    plan = get_object_or_404(
        SubscriptionPlan,
        id=plan_id,
        role=p.role
    )

    client = razorpay.Client(
        auth=(
            settings.RAZORPAY_KEY_ID,
            settings.RAZORPAY_KEY_SECRET
        )
    )

    order = client.order.create({
        'amount': int(plan.price * 100),
        'currency': 'INR',
        'payment_capture': 1
    })

    request.session['subscription_plan_id'] = plan.id
    request.session['subscription_order_id'] = order['id']

    return render(
        request,
        'subscription_checkout.html',
        {
            'plan': plan,
            'order': order,
            'razorpay_key': settings.RAZORPAY_KEY_ID
        }
    )

@login_required
def search_people(request):

    q = request.GET.get('q', '')

    organizers = Profile.objects.filter(
        role='ORGANIZER'
    )

    members = Profile.objects.filter(
        role='MEMBER'
    )

    if q:

        organizers = (
            organizers.filter(user__username__icontains=q)
            | organizers.filter(phone__icontains=q)
            | organizers.filter(location__icontains=q)
        )

        members = (
            members.filter(user__username__icontains=q)
            | members.filter(phone__icontains=q)
            | members.filter(location__icontains=q)
        )

    organizers = sorted(
        organizers.distinct(),
        key=lambda x: (
            not x.has_blue_tick(),
            -float(x.rating),
            -x.total_members()
        )
    )

    members = members.distinct()

    return render(
        request,
        'search_people.html',
        {
            'q': q,
            'organizers': organizers,
            'members': members
        }
    )



@csrf_exempt
@login_required
def subscription_verify(request):

    data = json.loads(request.body)

    try:

        client = razorpay.Client(
            auth=(
                settings.RAZORPAY_KEY_ID,
                settings.RAZORPAY_KEY_SECRET
            )
        )

        params_dict = {
            'razorpay_order_id': data.get('razorpay_order_id'),
            'razorpay_payment_id': data.get('razorpay_payment_id'),
            'razorpay_signature': data.get('razorpay_signature')
        }

        client.utility.verify_payment_signature(
            params_dict
        )

        p = prof(request.user)

        plan_id = request.session.get(
            'subscription_plan_id'
        )

        plan = SubscriptionPlan.objects.get(
            id=plan_id,
            role=p.role
        )

        end_date = timezone.now() + timezone.timedelta(
            days=plan.duration_days
        )

        UserSubscription.objects.update_or_create(
            profile=p,
            defaults={
                'plan': plan,
                'end_date': end_date,
                'active': True
            }
        )

        # SAVE REVENUE

        SubscriptionPayment.objects.create(
            profile=p,
            plan=plan,
            amount=plan.price,
            razorpay_payment_id=data.get(
                'razorpay_payment_id'
            )
        )

        notify_user(
            p.user,
            'Subscription Activated',
            f'{plan.name} activated successfully. Payment ID: {data.get("razorpay_payment_id")}',
            sender=p.user
        )

        request.session.pop(
            'subscription_plan_id',
            None
        )

        request.session.pop(
            'subscription_order_id',
            None
        )

        return JsonResponse({
            'status': 'success'
        })

    except Exception as e:

        return JsonResponse({
            'status': 'failed',
            'error': str(e)
        })
    


@login_required
def payment_receipt_pdf(request, id):

    pay = get_object_or_404(
        PaymentRecord,
        id=id
    )

    response = HttpResponse(
        content_type='application/pdf'
    )

    response['Content-Disposition'] = f'attachment; filename="receipt_{pay.id}.pdf"'

    p = canvas.Canvas(response, pagesize=A4)

    p.setFont("Helvetica-Bold", 18)
    p.drawString(180, 800, "ChitTrust Pro Receipt")

    p.setFont("Helvetica", 12)
    p.drawString(80, 740, f"Receipt ID: {pay.id}")
    p.drawString(80, 715, f"Chit: {pay.chit.title}")
    p.drawString(80, 690, f"Member: {pay.member.user.username}")
    p.drawString(80, 665, f"Month: {pay.month}")
    p.drawString(80, 640, f"Amount: Rs. {pay.amount}")
    p.drawString(80, 615, f"Status: {pay.status}")
    p.drawString(80, 590, f"Transaction ID: {pay.transaction_id or 'N/A'}")
    p.drawString(80, 565, f"Date: {timezone.now().strftime('%d-%m-%Y %I:%M %p')}")

    p.showPage()
    p.save()

    return response



@login_required
def wallet_statement_pdf(request):

    pfile = prof(request.user)

    wallet, created = Wallet.objects.get_or_create(
        profile=pfile
    )

    transactions = WalletTransaction.objects.filter(
        wallet=wallet
    ).order_by('-created_at')

    response = HttpResponse(
        content_type='application/pdf'
    )

    response['Content-Disposition'] = 'attachment; filename="wallet_statement.pdf"'

    pdf = canvas.Canvas(response, pagesize=A4)

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(170, 800, "ChitTrust Wallet Statement")

    pdf.setFont("Helvetica", 12)
    pdf.drawString(60, 760, f"User: {pfile.user.username}")
    pdf.drawString(60, 735, f"Current Balance: Rs. {wallet.balance}")
    pdf.drawString(60, 710, f"Generated: {timezone.now().strftime('%d-%m-%Y %I:%M %p')}")

    y = 670

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(60, y, "Date")
    pdf.drawString(180, y, "Type")
    pdf.drawString(260, y, "Amount")
    pdf.drawString(340, y, "Note")

    y -= 25
    pdf.setFont("Helvetica", 9)

    for t in transactions:

        if y < 60:
            pdf.showPage()
            y = 800

        pdf.drawString(60, y, t.created_at.strftime('%d-%m-%Y'))
        pdf.drawString(180, y, t.transaction_type)
        pdf.drawString(260, y, f"Rs. {t.amount}")
        pdf.drawString(340, y, t.note[:35])

        y -= 22

    pdf.showPage()
    pdf.save()

    return response



@login_required
def run_monthly_reminders(request):

    if not request.user.is_superuser:
        return redirect('dashboard')

    chits = ChitGroup.objects.all()

    count = 0

    for chit in chits:

        members = Profile.objects.filter(
            applications__chit=chit,
            applications__status='ACCEPTED'
        ).distinct()

        for member in members:

            notify_user(
                member,
                'Monthly Payment Reminder',
                f'Please pay ₹{chit.monthly_amount} for {chit.title}.',
                sender=chit.organizer
            )

            count += 1

    messages.success(
        request,
        f'{count} monthly reminders sent.'
    )

    return redirect('dashboard')




@login_required
def apply_late_fines(request):

    if not request.user.is_superuser:
        return redirect('dashboard')

    today = timezone.now().date()

    if today.day <= 10:
        messages.warning(
            request,
            'Late fine can be applied after 10th day only.'
        )
        return redirect('dashboard')

    chits = ChitGroup.objects.all()

    fine_amount = Decimal('50.00')

    fine_count = 0

    current_month = timezone.now().strftime('%B %Y')

    for chit in chits:

        members = Profile.objects.filter(
            applications__chit=chit,
            applications__status='ACCEPTED'
        ).distinct()

        for member in members:

            paid = PaymentRecord.objects.filter(
                chit=chit,
                member=member,
                month=current_month,
                status__in=['PAID', 'VERIFIED']
            ).exists()

            if not paid:

                wallet, created = Wallet.objects.get_or_create(
                    profile=member
                )

                wallet.balance = (
                    wallet.balance - fine_amount
                ).quantize(
                    Decimal('0.01'),
                    rounding=ROUND_HALF_UP
                )

                wallet.save()

                WalletTransaction.objects.create(
                    wallet=wallet,
                    amount=fine_amount,
                    transaction_type='DEBIT',
                    note=f'Late payment fine for {chit.title}'
                )

                notify_user(
                    member,
                    'Late Payment Fine',
                    f'₹{fine_amount} fine applied for {chit.title}.',
                    sender=chit.organizer
                )

                fine_count += 1

    messages.success(
        request,
        f'{fine_count} late fines applied.'
    )

    return redirect('dashboard')




@login_required
def auto_select_winner(request, chit_id):

    chit = get_object_or_404(
        ChitGroup,
        id=chit_id
    )

    p = prof(request.user)

    if chit.organizer != p and not request.user.is_superuser:
        return redirect('dashboard')

    members = Profile.objects.filter(
        applications__chit=chit,
        applications__status='ACCEPTED'
    ).distinct()

    if not members.exists():

        messages.error(
            request,
            'No accepted members found.'
        )

        return redirect('dashboard')

    current_month = timezone.now().strftime('%B %Y')

    already = ChitWinner.objects.filter(
        chit=chit,
        month=current_month
    ).exists()

    if already:
        messages.warning(
            request,
            'Winner already selected for this month.'
        )
        return redirect('dashboard')

    winner = random.choice(
        list(members)
    )

    ChitWinner.objects.create(
        chit=chit,
        winner=winner,
        month=current_month,
        amount=chit.monthly_amount
    )

    notify_user(
        winner,
        'Winner Selected',
        f'Congratulations! You won {chit.title}. Amount: ₹{chit.monthly_amount}',
        sender=chit.organizer
    )

    messages.success(
        request,
        f'{winner.user.username} selected as winner.'
    )

    return redirect('dashboard')



@login_required
def send_money(request, member_id):

    organizer = prof(request.user)

    if organizer.role != 'ORGANIZER':
        return redirect('dashboard')

    member = get_object_or_404(
        Profile,
        id=member_id,
        role='MEMBER'
    )

    organizer_wallet, created = Wallet.objects.get_or_create(
        profile=organizer
    )

    member_wallet, created = Wallet.objects.get_or_create(
        profile=member
    )

    if request.method == 'POST':

        amount = Decimal(
            request.POST.get('amount', '0')
        ).quantize(
            Decimal('0.01'),
            rounding=ROUND_HALF_UP
        )

        if amount <= 0:
            messages.error(request, 'Invalid amount')
            return redirect('send_money', member_id=member.id)

        if amount > organizer_wallet.balance:
            messages.error(
                request,
                f'Insufficient balance. Wallet balance ₹{organizer_wallet.balance}'
            )
            return redirect('send_money', member_id=member.id)

        organizer_wallet.balance -= amount
        organizer_wallet.save()

        member_wallet.balance += amount
        member_wallet.save()

        WalletTransaction.objects.create(
            wallet=organizer_wallet,
            amount=amount,
            transaction_type='DEBIT',
            note=f'Sent ₹{amount} to {member.user.username}'
        )

        WalletTransaction.objects.create(
            wallet=member_wallet,
            amount=amount,
            transaction_type='CREDIT',
            note=f'Received ₹{amount} from {organizer.user.username}'
        )

        notify_user(
        member.user,
       'Money Received',
        f'₹{amount} received from {organizer.user.username}.',
           sender=organizer.user
        )

        notify_user(
        organizer.user,
        'Money Sent',
        f'₹{amount} sent to {member.user.username}.',
         sender=organizer.user
        )

        messages.success(
            request,
            f'₹{amount} sent successfully.'
        )

        return redirect('wallet')

    return render(
        request,
        'send_money.html',
        {
            'member': member,
            'wallet': organizer_wallet
        }
    )



@login_required
def admin_dashboard(request):

    if not request.user.is_superuser:
        return redirect('dashboard')

    total_members = Profile.objects.filter(
        role='MEMBER'
    ).count()

    total_organizers = Profile.objects.filter(
        role='ORGANIZER'
    ).count()

    total_chits = ChitGroup.objects.count()

    total_wallet_balance = 0

    for w in Wallet.objects.all():
        total_wallet_balance += w.balance

    total_revenue = 0

    for t in WalletTransaction.objects.filter(
        transaction_type='CREDIT'
    ):
        total_revenue += t.amount

    total_subscription_revenue = 0

    for sp in SubscriptionPayment.objects.all():
        total_subscription_revenue += sp.amount

    total_withdraw_requests = WithdrawRequest.objects.count()

    latest_payments = PaymentRecord.objects.all().order_by('-id')[:10]

    latest_users = Profile.objects.all().order_by('-created_at')[:10]

    latest_subscription_payments = SubscriptionPayment.objects.all().order_by('-created_at')[:10]

    return render(
        request,
        'admin_dashboard.html',
        {
            'total_members': total_members,
            'total_organizers': total_organizers,
            'total_chits': total_chits,
            'total_revenue': total_revenue,
            'total_subscription_revenue': total_subscription_revenue,
            'total_wallet_balance': total_wallet_balance,
            'total_withdraw_requests': total_withdraw_requests,
            'latest_payments': latest_payments,
            'latest_users': latest_users,
            'latest_subscription_payments': latest_subscription_payments,
        }
    )

@login_required
def upload_kyc(request):

    p = prof(request.user)

    kyc = KYCRecord.objects.filter(
        profile=p
    ).first()

    if request.method == 'POST':

        form = KYCForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            if kyc:
                kyc.delete()

            obj = form.save(commit=False)
            obj.profile = p
            obj.status = 'PENDING'
            obj.save()

            admins = Profile.objects.filter(
                user__is_superuser=True
            )

            for admin in admins:

                notify_user(
                    admin.user,
                    'New KYC Request',
                    f'{p.user.username} submitted KYC for verification.',
                    sender=p.user
                )

            # User notification

            notify_user(
                p.user,
                'KYC Submitted',
                'Your KYC has been submitted successfully and is awaiting admin approval.',
                sender=p.user
            )

            messages.success(
                request,
                'KYC submitted successfully. Waiting for admin approval.'
            )

            return redirect('dashboard')

    else:
        form = KYCForm()

    return render(
        request,
        'upload_kyc.html',
        {
            'form': form,
            'kyc': kyc
        }
    )


@login_required
def kyc_action(request, id, action):

    if not request.user.is_superuser:
        return redirect('dashboard')

    kyc = get_object_or_404(
        KYCRecord,
        id=id
    )

    admin_profile = prof(request.user)

    if action == 'approve':

        kyc.status = 'APPROVED'
        kyc.save()

        kyc.profile.verified = True
        kyc.profile.save()

        notify_user(
            kyc.profile.user,
            'KYC Approved',
            'Your KYC has been approved. Your account is now verified.',
            sender=admin_profile.user
        )

        messages.success(
            request,
            'KYC approved successfully.'
        )

    elif action == 'reject':

        kyc.status = 'REJECTED'
        kyc.save()

        kyc.profile.verified = False
        kyc.profile.save()

        notify_user(
            kyc.profile.user,
            'KYC Rejected',
            'Your KYC was rejected. Please upload correct documents again.',
            sender=admin_profile.user
        )

        messages.success(
            request,
            'KYC rejected successfully.'
        )

    return redirect('admin_kyc')


@login_required
def admin_kyc(request):

    if not request.user.is_superuser:
        return redirect('dashboard')

    kycs = KYCRecord.objects.all().order_by(
        '-created_at'
    )

    return render(
        request,
        'admin_kyc.html',
        {
            'kycs': kycs
        }
    )



@login_required
def referrals(request):

    p = prof(request.user)

    referral_link = request.build_absolute_uri(
        f"/register/?ref={p.id}"
    )

    referrals = Referral.objects.filter(
        referrer=p
    ).order_by('-created_at')

    return render(request, 'referrals.html', {
        'referral_link': referral_link,
        'referrals': referrals
    })


@login_required
def leaderboard(request):

    top_organizers = sorted(
        Profile.objects.filter(role='ORGANIZER'),
        key=lambda x: (
            -float(x.rating),
            -x.total_members(),
            -x.trust_score
        )
    )[:10]

    top_members = Profile.objects.filter(
        role='MEMBER'
    ).order_by('-trust_score')[:10]

    top_referrers = Profile.objects.filter(
        referrals_made__isnull=False
    ).distinct()[:10]

    return render(request, 'leaderboard.html', {
        'top_organizers': top_organizers,
        'top_members': top_members,
        'top_referrers': top_referrers
    })


@login_required
def due_tracking(request):

    p = prof(request.user)

    current_month = timezone.now().strftime('%B %Y')

    if p.role == 'ORGANIZER':

        chits = ChitGroup.objects.filter(
            organizer=p
        )

        records = []

        for chit in chits:

            members = Profile.objects.filter(
                applications__chit=chit,
                applications__status='ACCEPTED'
            ).distinct()

            for member in members:

                paid = PaymentRecord.objects.filter(
                    chit=chit,
                    member=member,
                    month=current_month,
                    status__in=['PAID', 'VERIFIED']
                ).exists()

                records.append({
                    'chit': chit,
                    'member': member,
                    'amount': chit.monthly_amount,
                    'month': current_month,
                    'status': 'PAID' if paid else 'DUE'
                })

    else:

        apps = Application.objects.filter(
            member=p,
            status='ACCEPTED'
        )

        records = []

        for app in apps:

            paid = PaymentRecord.objects.filter(
                chit=app.chit,
                member=p,
                month=current_month,
                status__in=['PAID', 'VERIFIED']
            ).exists()

            records.append({
                'chit': app.chit,
                'member': p,
                'amount': app.chit.monthly_amount,
                'month': current_month,
                'status': 'PAID' if paid else 'DUE'
            })

    return render(request, 'due_tracking.html', {
        'records': records,
        'current_month': current_month
    })


@login_required
def monthly_collection_pdf(request):

    p = prof(request.user)

    if p.role != 'ORGANIZER' and not request.user.is_superuser:
        return redirect('dashboard')

    current_month = timezone.now().strftime('%B %Y')

    if request.user.is_superuser:
        payments = PaymentRecord.objects.filter(
            month=current_month
        )
    else:
        payments = PaymentRecord.objects.filter(
            chit__organizer=p,
            month=current_month
        )

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="monthly_collection_report.pdf"'

    pdf = canvas.Canvas(response, pagesize=A4)

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(130, 800, "ChitTrust Monthly Collection Report")

    pdf.setFont("Helvetica", 12)
    pdf.drawString(60, 760, f"Month: {current_month}")
    pdf.drawString(60, 735, f"Generated: {timezone.now().strftime('%d-%m-%Y %I:%M %p')}")

    y = 700

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(50, y, "Member")
    pdf.drawString(160, y, "Chit")
    pdf.drawString(300, y, "Amount")
    pdf.drawString(380, y, "Status")

    y -= 25
    pdf.setFont("Helvetica", 9)

    total = 0

    for pay in payments:

        if y < 60:
            pdf.showPage()
            y = 800

        pdf.drawString(50, y, pay.member.user.username[:15])
        pdf.drawString(160, y, pay.chit.title[:20])
        pdf.drawString(300, y, f"Rs. {pay.amount}")
        pdf.drawString(380, y, pay.status)

        if pay.status in ['PAID', 'VERIFIED']:
            total += pay.amount

        y -= 22

    y -= 20
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(50, y, f"Total Collected: Rs. {total}")

    pdf.showPage()
    pdf.save()

    return response



def verify_register_otp(request):

    pending_id = request.session.get('pending_register_id')

    if not pending_id:
        messages.error(request, 'Session expired. Please register again.')
        return redirect('register')

    pending = get_object_or_404(
        PendingRegisterOTP,
        id=pending_id
    )

    if pending.is_expired():

        messages.error(
            request,
            'OTP expired. Please resend OTP.'
        )

        return render(
            request,
            'verify_register_otp.html',
            {
                'pending': pending,
                'expired': True
            }
        )

    if request.method == 'POST':

        email_otp = request.POST.get('email_otp')

        if email_otp == pending.email_otp:

            u = User.objects.create_user(
                username=pending.username,
                email=pending.email,
                password=pending.password1
            )

            p = Profile.objects.create(
                user=u,
                role=pending.role,
                phone=pending.phone,
                aadhaar=pending.aadhaar,
                location=pending.location,
                address=pending.address,
                verified=False,
                trust_score=70 if pending.role == 'ORGANIZER' else 50
            )

            free_plan, created = SubscriptionPlan.objects.get_or_create(
                role=p.role,
                plan_type='FREE',
                defaults={
                    'name': '30 Days Free Trial',
                    'price': 0,
                    'duration_days': 30,
                    'features': '30 days free access'
                }
            )

            UserSubscription.objects.update_or_create(
                profile=p,
                defaults={
                    'plan': free_plan,
                    'active': True,
                    'end_date': timezone.now() + timezone.timedelta(days=30)
                }
            )

            ref_id = request.GET.get('ref') or request.session.get('register_ref')

            if ref_id:

                try:

                    referrer = Profile.objects.get(
                        id=ref_id
                    )

                    if referrer != p:

                        referral, created = Referral.objects.get_or_create(
                            referrer=referrer,
                            referred_user=p,
                            defaults={
                                'bonus': 50
                            }
                        )

                        if created:

                            wallet, created_wallet = Wallet.objects.get_or_create(
                                profile=referrer
                            )

                            wallet.balance += Decimal('50.00')
                            wallet.save()

                            WalletTransaction.objects.create(
                                wallet=wallet,
                                amount=Decimal('50.00'),
                                transaction_type='CREDIT',
                                note=f'Referral bonus for inviting {p.user.username}'
                            )

                            notify_user(
                                referrer,
                                'Referral Bonus',
                                f'₹50 referral bonus added for inviting {p.user.username}.',
                                sender=p
                            )

                except Exception:
                    pass

            pending.delete()

            request.session.pop('pending_register_id', None)
            request.session.pop('register_ref', None)

            messages.success(
                request,
                'Registration verified successfully. Please login.'
            )

            return redirect('login')

        messages.error(
            request,
            'Invalid Email OTP'
        )

    return render(
        request,
        'verify_register_otp.html',
        {
            'pending': pending,
            'expired': False
        }
    )



def resend_register_otp(request):

    pending_id = request.session.get('pending_register_id')

    if not pending_id:
        messages.error(request, 'Session expired. Please register again.')
        return redirect('register')

    pending = get_object_or_404(
        PendingRegisterOTP,
        id=pending_id
    )

    pending.email_otp = str(random.randint(100000, 999999))
    pending.created_at = timezone.now()
    pending.save()

    send_mail(
        'ChitTrust Pro Register OTP',
        f'Your OTP is {pending.email_otp}',
        settings.DEFAULT_FROM_EMAIL,
        [pending.email],
        fail_silently=False
    )

    messages.success(
        request,
        'OTP resent to your email.'
    )

    return redirect('verify_register_otp')


def send_phone_otp(phone, otp):

    import requests

    phone = str(phone).replace('+91', '').replace(' ', '')

    url = "https://www.fast2sms.com/dev/bulkV2"

    headers = {
        "authorization": settings.FAST2SMS_API_KEY
    }

    params = {
        "route": "otp",
        "variables_values": otp,
        "numbers": phone
    }

    response = requests.get(
        url,
        headers=headers,
        params=params
    )

    print("FAST2SMS STATUS:", response.status_code)
    print("FAST2SMS RESPONSE:", response.text)

    return response.json()




@login_required
def edit_profile(request):

    p = prof(request.user)

    if request.method == 'POST':

        form = ProfileEditForm(
            request.POST,
            request.FILES,
            instance=p,
            user=request.user
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Profile updated successfully.'
            )

            return redirect('dashboard')

    else:

        form = ProfileEditForm(
            instance=p,
            user=request.user
        )

    return render(
        request,
        'edit_profile.html',
        {
            'form': form,
            'p': p
        }
    )



@login_required
def remove_profile_photo(request):

    p = prof(request.user)

    if p.profile_photo:
        p.profile_photo.delete(save=False)
        p.profile_photo = None
        p.save()

    messages.success(
        request,
        'Profile photo removed successfully.'
    )

    return redirect('upload_profile_photo')




@login_required
def about_page(request):

    return render(request, 'about.html')



@login_required
def clear_ai_history(request):

    AIChat.objects.filter(
        user=request.user
    ).delete()

    messages.success(request, 'AI chat history cleared.')

    return redirect('ai')


@login_required
def delete_ai_chat(request, chat_id):

    chat = get_object_or_404(
        AIChat,
        id=chat_id,
        user=request.user
    )

    chat.delete()

    messages.success(request, 'Chat deleted successfully.')

    return redirect('ai')