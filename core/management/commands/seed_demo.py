from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import *
class Command(BaseCommand):
    def handle(self,*a,**k):
        admin,_=User.objects.get_or_create(username='admin',defaults={'email':'admin@demo.com','is_staff':True,'is_superuser':True})
        admin.set_password('admin123'); admin.is_staff=True; admin.is_superuser=True; admin.save()
        Profile.objects.get_or_create(user=admin,defaults={'role':'ADMIN','phone':'9999999990','location':'Bengaluru','trust_score':100})
        org,_=User.objects.get_or_create(username='organizer1',defaults={'email':'org@demo.com','first_name':'Ravi'})
        org.set_password('organizer123'); org.save()
        op,_=Profile.objects.get_or_create(user=org,defaults={'role':'ORGANIZER','phone':'9999999991','aadhaar':'XXXX1111','location':'Bengaluru','address':'BTM','sangha_name':'Ravi Trusted Chits','is_verified':True,'trust_score':92,'rating':4.8,'completed_chits':34})
        mem,_=User.objects.get_or_create(username='member1',defaults={'email':'mem@demo.com','first_name':'Shreyas'})
        mem.set_password('member123'); mem.save()
        mp,_=Profile.objects.get_or_create(user=mem,defaults={'role':'MEMBER','phone':'9999999992','aadhaar':'XXXX2222','location':'Bengaluru','address':'Bengaluru','is_verified':True,'trust_score':70})
        ChitGroup.objects.get_or_create(organizer=op,title='Bengaluru Gold Monthly Chit',defaults={'description':'Trusted verified chit group','location':'Bengaluru','total_amount':500000,'monthly_amount':10000,'percentage':5,'duration_months':50,'max_members':50,'required_docs':'Aadhaar, Photo, Phone, Address Proof'})
        self.stdout.write(self.style.SUCCESS('Demo data created'))
