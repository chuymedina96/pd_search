from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
import csv
from django.contrib import messages
from .models import *
from django.core.files.storage import FileSystemStorage
import os
from django.urls import reverse
from django.core.paginator import Paginator
from django.db.models import Avg, Count
from django.utils.translation import gettext as _

import stripe
from django.conf import settings as django_settings
from better_profanity import profanity
stripe.api_key = django_settings.STRIPE_SECRET_KEY
profanity.load_censor_words()

_MONTHLY_PRICE_CACHE = {}

def _get_monthly_price_id(amount_dollars):
    key = str(amount_dollars)
    if key in _MONTHLY_PRICE_CACHE:
        return _MONTHLY_PRICE_CACHE[key]
    lookup_key = f"searchcpd_monthly_{key}"
    prices = stripe.Price.list(lookup_keys=[lookup_key], limit=1)
    if prices.data:
        _MONTHLY_PRICE_CACHE[key] = prices.data[0].id
        return prices.data[0].id
    price = stripe.Price.create(
        unit_amount=int(amount_dollars) * 100,
        currency="usd",
        recurring={"interval": "month"},
        product_data={"name": f"SearchCPD Monthly Support — ${amount_dollars}/mo"},
        lookup_key=lookup_key,
    )
    _MONTHLY_PRICE_CACHE[key] = price.id
    return price.id


# Create your views here.
def home(request):
    return render(request, "search/home.html", {"title": "Home"})


def about(request):
    return render(request, "search/about.html", {"title": "About"})


def rated(request):
    officers_qs = (
        Officer.objects
        .filter(reviews__isnull=False)
        .annotate(avg_rating=Avg('reviews__rating'), review_count=Count('reviews'))
        .distinct()
        .order_by('-review_count', 'lastName')
    )

    paginator = Paginator(officers_qs, 25)
    page_obj  = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj':    page_obj,
        'total':       paginator.count,
        'title':       'Officers Rated',
    }
    return render(request, "search/officers-rated.html", context)


def donations_page(request):
    return render(request, "search/donate.html", {
        "title": "Donate!",
        "stripe_public_key": django_settings.STRIPE_PUBLIC_KEY,
    }) 


def charge(request):
    if request.method != 'POST':
        return redirect(reverse('donate'))

    amount = request.POST.get('amount', '25')
    try:
        customer = stripe.Customer.create(
            email=request.POST.get('email', ''),
            name=request.POST.get('nickname', 'Supporter'),
            source=request.POST['stripeToken'],
        )
        stripe.Charge.create(
            customer=customer.id,
            amount=int(amount) * 100,
            currency='usd',
            description=f"SearchCPD one-time donation — ${amount}",
        )
    except stripe.error.StripeError as e:
        messages.error(request, getattr(e, 'user_message', str(e)))
        return redirect(reverse('donate'))

    return redirect(reverse('success', args=[amount]))

def subscribe(request):
    if request.method != 'POST':
        return redirect(reverse('donate'))

    amount           = request.POST.get('amount', '25')
    email            = request.POST.get('email', '')
    nickname         = request.POST.get('nickname', 'Supporter')
    payment_method   = request.POST.get('paymentMethodId', '')

    try:
        price_id = _get_monthly_price_id(amount)
        customer = stripe.Customer.create(
            email=email,
            name=nickname,
            payment_method=payment_method,
            invoice_settings={'default_payment_method': payment_method},
        )
        subscription = stripe.Subscription.create(
            customer=customer.id,
            items=[{'price': price_id}],
            expand=['latest_invoice.payment_intent'],
        )
        pi = subscription.latest_invoice.payment_intent
        if pi and pi.status == 'requires_action':
            return JsonResponse({
                'requires_action': True,
                'client_secret': pi.client_secret,
                'amount': amount,
            })
        return redirect(reverse('success', args=[f'{amount}-monthly']))
    except stripe.error.StripeError as e:
        messages.error(request, getattr(e, 'user_message', str(e)))
        return redirect(reverse('donate'))


def successMsg(request, args):
    return render(request, 'search/success.html', {'amount': args})


def populate(request):
    with open('/Users/chuy/Documents/projects/python/django/cpd_search_app/pd_searchv3/apps/search/cpd.csv', 'r') as csvfile:

        cop_data = csv.DictReader(csvfile) 
        
        for line in cop_data:
            Officer.objects.create(firstName = line['FIRST_NAME'], middleIn=line['MI'],lastName = line['LAST_NAME'], badge=line['STAR1'], unit=line['CPD_UNIT'], rank=line['RANK'])


def searchresult(request):

    q = request.POST.get('q', '').strip()

    if not q:
        messages.error(request, _("Please enter a badge number or officer name."))
        return redirect("/")

    # Try exact badge match first — get() hits once; MultipleObjectsReturned falls through to name search
    try:
        officer = Officer.objects.get(badge=q)
        return redirect(f"/officers/{officer.id}/")
    except (Officer.DoesNotExist, Officer.MultipleObjectsReturned):
        pass

    # Fall back to name search (last name or full name)
    parts = q.split()
    if len(parts) >= 2:
        name_qs = Officer.objects.filter(
            firstName__icontains=parts[0], lastName__icontains=parts[1]
        ) | Officer.objects.filter(
            firstName__icontains=parts[1], lastName__icontains=parts[0]
        )
    else:
        name_qs = Officer.objects.filter(lastName__icontains=q) | Officer.objects.filter(firstName__icontains=q)

    name_qs = name_qs.distinct()
    total = name_qs.count()

    if total == 1:
        return redirect(f"/officers/{name_qs.first().id}/")
    elif total > 1:
        return render(request, "search/search_results.html", {
            "officers": name_qs[:100],
            "total": total,
            "capped": total > 100,
            "query": q,
            "title": f'Results for "{q}"',
        })

    messages.error(request, _('No officer found matching "%(q)s". Try a badge number or last name.') % {'q': q})
    return redirect("/")


def viewOfficer(request, officer_id):
    officer = get_object_or_404(Officer, id=officer_id)
    reviews = officer.reviews.all().order_by('-created_at')
    avg     = reviews.aggregate(avg=Avg('rating'))['avg']

    context = {
        'officer':   officer,
        'reviews':   reviews,
        'avgRating': round(avg) if avg is not None else "N/A",
    }
    return render(request, "search/view.html", context)


def postreview(request):
    officer_id = request.POST['cop']
    title      = request.POST.get('title', '').strip()
    text       = request.POST.get('message', '').strip()

    if profanity.contains_profanity(title) or profanity.contains_profanity(text):
        messages.error(request, _("Your review contains language that doesn't meet our community guidelines. Please revise and resubmit."))
        return redirect(f"/officers/{officer_id}")

    if not title or not text:
        messages.error(request, _("Please include both a title and a description for your review."))
        return redirect(f"/officers/{officer_id}")

    Review.objects.create(
        title=title,
        text=text,
        rating=request.POST.get('rating', 5),
        officer=get_object_or_404(Officer, id=officer_id),
    )
    messages.success(request, _("Thank you. Your review has been submitted."))
    return redirect(f"/officers/{officer_id}")


def display_cops(request):

    html_output = ''
    names = []
    full_time = 0
    part_time = 0
    salary_total = 0.00
    six_figs = 0
    
    with open('/Users/chuy/Documents/projects/python/django/cpd_search_app/pd_searchv3/apps/search/cpd.csv', 'r') as csvfile:

        cop_data = csv.DictReader(csvfile)
        
        for line in cop_data:
            names.append(f"{line['Name']} {line['Job Titles']} {line['Full or Part-Time']} {line['Salary or Hourly']} {line['Typical Hours']} {line['Annual Salary']} {line['Hourly Rate']}")
            if(line['Full or Part-Time'] == "F"):
                full_time += 1
                salary_total += float(line['Annual Salary'])
                if(float(line['Annual Salary']) >= 100000.00):
                    six_figs += 1
            if(line['Full or Part-Time'] == "P"):
                part_time += 1
    # print(names)
    
    context = {
        'Name' : line['Name'],
        'Job_Titles' : line['Job Titles'],
        'Full_or_Part-Time' : line['Full or Part-Time'],
        'Salary_or_Hourly' : line['Salary or Hourly'],
        'Typical_Hours' : line['Typical Hours'],
        'Annual_Salary' : line['Annual Salary'],
        'Hourly_Rate' :line['Hourly Rate'],
        'officers' : Officer.objects.all() 
        
    }
    # for name in names:
    #     print(name)
    #     print(len(names))
    #     print(full_time)
    #     print(part_time)
    #     print("Average salary of full time cops: " + str(round(salary_total/len(names),2)))
    #     print(f"Cops making six figures or more: {str(six_figs)} ({str(int(round(six_figs/len(names),#2)*100))}% of all cops)")

    return render(request, "search/cpd_cops.html", context)