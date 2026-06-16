from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Profile(models.Model):

    ROLE = (
        ('MEMBER', 'Member'),
        ('ORGANIZER', 'Organizer'),
        ('ADMIN', 'Admin'),
    )

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    sangha_name = models.CharField(
        max_length=150,
        blank=True
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE,
        default='MEMBER'
    )

    phone = models.CharField(max_length=20)

    aadhaar = models.CharField(
        max_length=20,
        blank=True
    )

    pan = models.CharField(
        max_length=20,
        blank=True
    )

    location = models.CharField(
        max_length=150
    )

    address = models.TextField(
        blank=True
    )

    profile_photo = models.ImageField(
        upload_to='profiles/',
        blank=True,
        null=True
    )

    trust_score = models.PositiveIntegerField(
        default=50
    )

    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0
    )

    verified = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    last_seen = models.DateTimeField(
        auto_now=True
    )

    profile_photo = models.ImageField(upload_to='profiles/', blank=True, null=True)

    def update_trust_score(self):

        approved_payments = PaymentRequest.objects.filter(
            member=self,
            status='APPROVED'
        ).count()

        complaints = Complaint.objects.filter(
            by=self
        ).count()

        score = 50
        score += approved_payments * 2
        score -= complaints * 5

        if score > 100:
            score = 100

        if score < 0:
            score = 0

        self.trust_score = score
        self.save()

    def update_rating(self):

        ratings = Rating.objects.filter(
            organizer=self
        )

        if ratings.exists():

            avg = (
                sum(r.stars for r in ratings)
                / ratings.count()
            )

            self.rating = round(avg, 2)

        else:

            self.rating = 0

        self.save()

    def total_members(self):

        if self.role != 'ORGANIZER':
            return 0

        return Application.objects.filter(
            chit__organizer=self,
            status='ACCEPTED'
        ).count()

    def has_blue_tick(self):

        try:

            active_subscription = UserSubscription.objects.filter(
                profile=self,
                active=True,
                end_date__gte=timezone.now()
            ).exists()

        except:

            active_subscription = False

        return (
            self.role == 'ORGANIZER'
            and self.verified
            and float(self.rating) >= 4.5
            and self.total_members() >= 100
            and active_subscription
        )

    def __str__(self):

        return f"{self.user.username} - {self.role}"
    

class Rating(models.Model):
    organizer = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='received_ratings'
    )

    member = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='given_ratings'
    )

    stars = models.PositiveIntegerField()

    review = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def total_members(self):

        if self.role != 'ORGANIZER':
            return 0

        return Application.objects.filter(
            chit__organizer=self,
            status='ACCEPTED'
        ).count()


    def has_blue_tick(self):

        active_subscription = UserSubscription.objects.filter(
            profile=self,
            active=True,
            end_date__gte=timezone.now()
        ).exists()

        return (
            self.role == 'ORGANIZER'
            and self.verified
            and self.rating >= 4.5
            and self.total_members() >= 100
            and active_subscription
        )

def __str__(self):
    return f"{self.organizer.user.username} - {self.stars}"
    

class KYC(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    )

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='kyc_records'
    )

    aadhaar_image = models.ImageField(
        upload_to='kyc/aadhaar/'
    )

    pan_image = models.ImageField(
        upload_to='kyc/pan/'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    admin_note = models.TextField(
        blank=True
    )

    submitted_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.profile.user.username} - {self.status}"
    

class Plan(models.Model):
    name = models.CharField(max_length=100)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    duration_days = models.PositiveIntegerField()

    max_chits = models.PositiveIntegerField(default=5)

    max_members = models.PositiveIntegerField(default=100)

    verified_badge = models.BooleanField(default=False)

    ai_features = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class Subscription(models.Model):
    organizer = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE
    )

    plan = models.ForeignKey(
        Plan,
        on_delete=models.CASCADE
    )

    start_date = models.DateField()

    end_date = models.DateField()

    active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.organizer.user.username} - {self.plan.name}"


class ChitGroup(models.Model):
    STATUS=(('OPEN','Open'),('RUNNING','Running'),('COMPLETED','Completed'),('CLOSED','Closed'))
    organizer=models.ForeignKey(Profile,on_delete=models.CASCADE,related_name='chits')
    title=models.CharField(max_length=150)
    description=models.TextField()
    location=models.CharField(max_length=150)
    total_amount=models.DecimalField(max_digits=12,decimal_places=2)
    monthly_amount=models.DecimalField(max_digits=10,decimal_places=2)
    percentage=models.DecimalField(max_digits=5,decimal_places=2,default=0)
    duration_months=models.PositiveIntegerField()
    max_members=models.PositiveIntegerField()
    required_docs=models.TextField(default='Aadhaar, Photo, Phone, Address Proof')
    status=models.CharField(max_length=20,choices=STATUS,default='OPEN')
    created_at=models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.title

class Application(models.Model):
    STATUS=(('PENDING','Pending'),('ACCEPTED','Accepted'),('REJECTED','Rejected'))
    chit=models.ForeignKey(ChitGroup,on_delete=models.CASCADE,related_name='applications')
    member=models.ForeignKey(Profile,on_delete=models.CASCADE,related_name='applications')
    name=models.CharField(max_length=150)
    phone=models.CharField(max_length=20)
    aadhaar=models.CharField(max_length=20)
    address=models.TextField()
    note=models.TextField(blank=True)
    status=models.CharField(max_length=20,choices=STATUS,default='PENDING')
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: unique_together=('chit','member')
    def __str__(self): return f'{self.member.user.username} -> {self.chit.title}'

class PaymentRecord(models.Model):
    STATUS=(('PENDING','Pending'),('PAID','Paid'),('VERIFIED','Verified'),('DISPUTED','Disputed'))
    chit=models.ForeignKey(ChitGroup,on_delete=models.CASCADE,related_name='payments')
    member=models.ForeignKey(Profile,on_delete=models.CASCADE,related_name='payments')
    month=models.CharField(max_length=30)
    amount=models.DecimalField(max_digits=10,decimal_places=2)
    mode=models.CharField(max_length=50,default='UPI/Cash/Bank')
    transaction_id=models.CharField(max_length=100,blank=True)
    status=models.CharField(max_length=20,choices=STATUS,default='PENDING')
    created_at=models.DateTimeField(auto_now_add=True)
    paid_at=models.DateTimeField(null=True,blank=True)
    def __str__(self): return f'{self.member.user.username} ₹{self.amount}'

class Complaint(models.Model):
    STATUS=(('OPEN','Open'),('RESOLVED','Resolved'),('REJECTED','Rejected'))
    by=models.ForeignKey(Profile,on_delete=models.CASCADE,related_name='complaints')
    against=models.ForeignKey(Profile,on_delete=models.SET_NULL,null=True,blank=True,related_name='complaints_against')
    subject=models.CharField(max_length=150)
    description=models.TextField()
    emergency=models.BooleanField(default=False)
    status=models.CharField(max_length=20,choices=STATUS,default='OPEN')
    created_at=models.DateTimeField(auto_now_add=True)

class Notification(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    title = models.CharField(max_length=255)

    message = models.TextField()

    is_read = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )


    
class ChatRoom(models.Model):
    chit=models.ForeignKey(ChitGroup,on_delete=models.CASCADE)
    organizer=models.ForeignKey(Profile,on_delete=models.CASCADE,related_name='org_rooms')
    member=models.ForeignKey(Profile,on_delete=models.CASCADE,related_name='member_rooms')

class ChatMessage(models.Model):
    room = models.ForeignKey(
        ChatRoom,
        on_delete=models.CASCADE,
        related_name='messages'
    )

    sender = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE
    )

    message = models.TextField(
        blank=True
    )

    file = models.FileField(
        upload_to='chat_files/',
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    is_read = models.BooleanField(
    default=False
)

    def __str__(self):
        return f"{self.sender.user.username} - {self.created_at}"

class Wallet(models.Model):
    profile = models.OneToOneField(
        Profile,
        on_delete=models.CASCADE
    )

    balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    def __str__(self):
        return f"{self.profile.user.username} Wallet"


class PaymentMethod(models.Model):
    name = models.CharField(max_length=100)

    upi_id = models.CharField(
        max_length=200,
        blank=True
    )

    qr_image = models.ImageField(
        upload_to='payments/',
        blank=True,
        null=True
    )

    active = models.BooleanField(
        default=True
    )

    def __str__(self):
        return self.name


class PaymentRequest(models.Model):

    STATUSS = (
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('DISPUTED', 'Disputed'),
    )

    member = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='member_payments'
    )

    organizer = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='organizer_payments'
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    screenshot = models.ImageField(
        upload_to='payment_proofs/',
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUSS,
        default='PENDING'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )
    

class OrganizerWallet(models.Model):

    organizer = models.OneToOneField(
        Profile,
        on_delete=models.CASCADE
    )

    balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )



class WalletTransaction(models.Model):
    TYPE_CHOICES = (
        ('CREDIT', 'Credit'),
        ('DEBIT', 'Debit'),
    )

    wallet = models.ForeignKey(
        Wallet,
        on_delete=models.CASCADE,
        related_name='transactions'
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    transaction_type = models.CharField(
        max_length=20,
        choices=TYPE_CHOICES
    )

    note = models.CharField(
        max_length=255,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.wallet.profile.user.username} - {self.transaction_type} - ₹{self.amount}"
    

class WithdrawRequest(models.Model):

    STATUS = (
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    )

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    bank_name = models.CharField(
        max_length=100,
        blank=True
    )

    account_number = models.CharField(
        max_length=50,
        blank=True
    )

    ifsc = models.CharField(
        max_length=20,
        blank=True
    )

    upi_id = models.CharField(
        max_length=100,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS,
        default='PENDING'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.profile.user.username} ₹{self.amount}"

class ChitWinner(models.Model):

    chit = models.ForeignKey(
        ChitGroup,
        on_delete=models.CASCADE
    )

    winner = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE
    )

    month = models.CharField(
        max_length=30
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    selected_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.chit.title} - {self.winner.user.username}"
    


class BankAccount(models.Model):

    profile = models.OneToOneField(
        Profile,
        on_delete=models.CASCADE
    )

    account_holder = models.CharField(
        max_length=100
    )

    bank_name = models.CharField(
        max_length=100
    )

    account_number = models.CharField(
        max_length=30
    )

    ifsc = models.CharField(
        max_length=20
    )

    upi_id = models.CharField(
        max_length=100,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.profile.user.username
    


class LoginOTP(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    otp = models.CharField(
        max_length=6
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    verified = models.BooleanField(
        default=False
    )

    def __str__(self):
        return f"{self.user.username} - {self.otp}"
    

class PasswordResetOTP(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    otp = models.CharField(
        max_length=6
    )

    is_used = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.user.username} - {self.otp}"
    


class PhoneOTP(models.Model):

    phone = models.CharField(max_length=20)

    otp = models.CharField(max_length=6)

    created_at = models.DateTimeField(auto_now_add=True)

    verified = models.BooleanField(default=False)



class SubscriptionPlan(models.Model):

    ROLE_CHOICES = (
        ('MEMBER', 'Member'),
        ('ORGANIZER', 'Organizer'),
    )

    PLAN_TYPES = (
        ('FREE', 'Free Trial'),
        ('MONTHLY', 'Monthly'),
        ('YEARLY', 'Yearly'),
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES
    )

    plan_type = models.CharField(
        max_length=20,
        choices=PLAN_TYPES
    )

    name = models.CharField(
        max_length=100
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    duration_days = models.IntegerField()

    features = models.TextField(
        blank=True
    )

    def __str__(self):
        return f"{self.role} - {self.name}"


class UserSubscription(models.Model):

    profile = models.OneToOneField(
        Profile,
        on_delete=models.CASCADE
    )

    plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    start_date = models.DateTimeField(
        auto_now_add=True
    )

    end_date = models.DateTimeField()

    active = models.BooleanField(
        default=True
    )

    def is_active(self):
        return self.active and self.end_date >= timezone.now()

    def __str__(self):
        return f"{self.profile.user.username} subscription"
    

class KYCRecord(models.Model):

    STATUSS = (
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    )

    profile = models.OneToOneField(
        Profile,
        on_delete=models.CASCADE
    )

    aadhaar_image = models.ImageField(
        upload_to='kyc/aadhaar/'
    )

    pan_image = models.ImageField(
        upload_to='kyc/pan/'
    )

    selfie_image = models.ImageField(
        upload_to='kyc/selfie/'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUSS,
        default='PENDING'
    )

    remarks = models.TextField(
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.profile.user.username
    


class Referral(models.Model):

    referrer = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='referrals_made'
    )

    referred_user = models.OneToOneField(
        Profile,
        on_delete=models.CASCADE,
        related_name='referred_by'
    )

    bonus = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=50
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.referrer.user.username} -> {self.referred_user.user.username}"



class RegisterOTP(models.Model):

    email = models.EmailField()

    phone = models.CharField(
        max_length=20
    )

    email_otp = models.CharField(
        max_length=6
    )

    phone_otp = models.CharField(
        max_length=6
    )

    verified = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )



class PendingRegisterOTP(models.Model):

    username = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20)

    password1 = models.CharField(max_length=255)
    role = models.CharField(max_length=20)
    aadhaar = models.CharField(max_length=20, blank=True)
    location = models.CharField(max_length=150)
    address = models.TextField(blank=True)

    email_otp = models.CharField(max_length=6)
    phone_otp = models.CharField(max_length=6)

    created_at = models.DateTimeField(auto_now_add=True)

    def is_expired(self):
       return timezone.now() > self.created_at + timezone.timedelta(minutes=1)

    def __str__(self):
        return self.username
    

class AIChat(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    question = models.TextField()
    answer = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']



class SubscriptionPayment(models.Model):

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE
    )

    plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.CASCADE
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    razorpay_payment_id = models.CharField(
        max_length=200,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.profile.user.username} - ₹{self.amount}"
    



class SubscriptionPayment(models.Model):

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE
    )

    plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.CASCADE
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    razorpay_payment_id = models.CharField(
        max_length=200,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.profile.user.username} - ₹{self.amount}"