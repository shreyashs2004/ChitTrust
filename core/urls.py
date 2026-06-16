from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [

    path('', views.home, name='home'),

    path('register/', views.register, name='register'),

    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='login.html'
        ),
        name='login'
    ),

    path(
        'logout/',
        auth_views.LogoutView.as_view(),
        name='logout'
    ),

    path('dashboard/', views.dashboard, name='dashboard'),

    path('chits/', views.chits, name='chits'),

    path('chits/create/', views.create_chit, name='create_chit'),

    path('chits/<int:id>/', views.chit_detail, name='chit_detail'),

    path('chits/<int:id>/apply/', views.apply_chit, name='apply_chit'),

    path(
        'applications/<int:id>/<str:action>/',
        views.application_action,
        name='application_action'
    ),

    path('payments/', views.payments, name='payments'),

    path('payments/create/', views.create_payment, name='create_payment'),

    path(
        'payments/<int:id>/<str:action>/',
        views.payment_action,
        name='payment_action'
    ),

    path('complaints/', views.complaints, name='complaints'),

    path(
        'complaints/create/',
        views.create_complaint,
        name='create_complaint'
    ),

    path('notifications/', views.notifications, name='notifications'),

    path('chat/<int:id>/', views.chat, name='chat'),

    path(
        'chat/start/<int:profile_id>/',
        views.start_chat,
        name='start_chat'
    ),

    path('ai/', views.ai, name='ai'),

    path('wallet/', views.wallet, name='wallet'),

    path('withdraw/', views.withdraw_request, name='withdraw_request'),

    path(
        'withdraw/<int:id>/approve/',
        views.approve_withdraw,
        name='approve_withdraw'
    ),

    path(
        'withdraw-requests/',
        views.withdraw_requests,
        name='withdraw_requests'
    ),

    path(
        'bank-account/',
        views.bank_account,
        name='bank_account'
    ),

    path(
        'pay/<int:organizer_id>/',
        views.make_payment,
        name='make_payment'
    ),

    path(
        'organizer/payment-requests/',
        views.organizer_payment_requests,
        name='organizer_payment_requests'
    ),

    path(
        'payment-request/<int:payment_id>/<str:action>/',
        views.payment_request_action,
        name='payment_request_action'
    ),

    path(
        'payment/<int:id>/receipt/',
        views.payment_receipt,
        name='payment_receipt'
    ),

    path(
        'razorpay/verify/',
        views.razorpay_verify,
        name='razorpay_verify'
    ),


    path(
        'rate/<int:organizer_id>/',
        views.give_rating,
        name='give_rating'
    ),

    path(
        'organizer/<int:organizer_id>/',
        views.organizer_profile,
        name='organizer_profile'
    ),

    path(
        'member/<int:member_id>/',
        views.member_profile,
        name='member_profile'
    ),

    path(
        'profile/photo/',
        views.upload_profile_photo,
        name='upload_profile_photo'
    ),

    path(
        'chit/<int:chit_id>/winner/',
        views.select_winner,
        name='select_winner'
    ),

    path(
        'winner-history/',
        views.winner_history,
        name='winner_history'
    ),

    path('analytics/', views.analytics, name='analytics'),

    path('otp-login/', views.otp_login, name='otp_login'),

    path('verify-otp/', views.verify_otp, name='verify_otp'),

    path(
        'forgot-password/',
        views.forgot_password,
        name='forgot_password'
    ),

    path(
        'verify-reset-otp/',
        views.verify_reset_otp,
        name='verify_reset_otp'
    ),

    path(
        'reset-new-password/',
        views.reset_new_password,
        name='reset_new_password'
    ),
path('wallet/add-money/', views.add_money, name='add_money'),
path('wallet/add-money/verify/', views.wallet_add_money_verify, name='wallet_add_money_verify'),
path('subscriptions/', views.subscription_plans, name='subscription_plans'),

path(
    'subscriptions/<int:plan_id>/buy/',
    views.buy_subscription,
    name='buy_subscription'
),

path('search/', views.search_people, name='search_people'),
path(
    'subscriptions/verify/',
    views.subscription_verify,
    name='subscription_verify'
),
path('wallet/statement/pdf/', views.wallet_statement_pdf, name='wallet_statement_pdf'),
path('payment/<int:id>/receipt/pdf/', views.payment_receipt_pdf, name='payment_receipt_pdf'),
path('run-monthly-reminders/', views.run_monthly_reminders, name='run_monthly_reminders'),
path('apply-late-fines/', views.apply_late_fines, name='apply_late_fines'),
path('auto-winner/<int:chit_id>/', views.auto_select_winner, name='auto_select_winner'),
path(
    'send-money/<int:member_id>/',
    views.send_money,
    name='send_money'
),
path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
path(
    'upload-kyc/',
    views.upload_kyc,
    name='upload_kyc'
),

path(
    'admin-kyc/',
    views.admin_kyc,
    name='admin_kyc'
),

path(
    'kyc/<int:id>/<str:action>/',
    views.kyc_action,
    name='kyc_action'
),

path('referrals/', views.referrals, name='referrals'),
path('leaderboard/', views.leaderboard, name='leaderboard'),
path('due-tracking/', views.due_tracking, name='due_tracking'),
path('monthly-report/pdf/', views.monthly_collection_pdf, name='monthly_collection_pdf'),

path(
    'verify-register-otp/',
    views.verify_register_otp,
    name='verify_register_otp'
),

path(
    'resend-register-otp/',
    views.resend_register_otp,
    name='resend_register_otp'
),

path('profile/edit/', views.edit_profile, name='edit_profile'),

path(
    'profile/photo/remove/',
    views.remove_profile_photo,
    name='remove_profile_photo'
),
path('about/', views.about_page, name='about_page'),
path('ai/chat/<int:chat_id>/delete/', views.delete_ai_chat, name='delete_ai_chat'),
path('ai/history/clear/', views.clear_ai_history, name='clear_ai_history'),
]