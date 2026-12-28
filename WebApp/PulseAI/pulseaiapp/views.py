from django.conf import settings
from django.contrib import auth, messages
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from google.cloud import bigquery

from .demo import DemoClient
from .models import PulseAIAgent
from .triage import annotate_alert, annotate_case

# DEMO_MODE is set only by settings_demo.py (see run_demo.py)
bigquery_client = DemoClient() if getattr(settings, "DEMO_MODE", False) else bigquery.Client()


def handleLogin(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(username=username, password=password)
        if user is not None:
            auth.login(request, user)

            if request.user.is_authenticated:
                messages.success(request, 'Logged in Successfully!')
                return HttpResponseRedirect(reverse("mainpage"))

        messages.error(request, 'Authentication Failed! Please check credentials')
    return render(request, "login.html")


def handleSignup(request):
    if request.method == "POST":
        fullname = request.POST.get("fullname")
        email = request.POST.get("email")
        password = request.POST.get("password")
        username = email.split("@")[0]
        fullname = fullname.split()
        user = User.objects.create_user(email=email, username=username,password=password)

        user.first_name = fullname[0]
        if len(fullname) > 1:
            user.last_name = fullname[1]
        else:
            user.last_name = ""

        user.save()

        messages.success(request, "Successfully Signed Up! Please login now")

    return HttpResponseRedirect(reverse("login"))


def handleLogout(request):
    if request.user.is_authenticated:
        auth.logout(request)
        messages.success(request, "Successfully Logged out!")
    return HttpResponseRedirect(reverse("mainpage"))


def mainpage(request):
    is_agent = len(PulseAIAgent.objects.filter(agent_id=request.user.id)) > 0
    return render(request, "index.html", {"is_agent": is_agent})


def chat(request):
    if request.user.is_authenticated:
        is_agent = len(PulseAIAgent.objects.filter(agent_id=request.user.id)) > 0
        return render(request, "chat.html", {"is_agent": is_agent})
    else:
        return HttpResponseRedirect(reverse("login"))

def activityFeed(request):
    is_agent = len(PulseAIAgent.objects.filter(agent_id=request.user.id)) > 0
    query_job1 = bigquery_client.query('''
        select * from `ConfluentData.emergency_triggers` order by summed_ts desc;
    ''')

    # Each row gets display text plus a PulseRules triage result (see triage.py).
    data = [annotate_alert(dict(r)) for r in query_job1.result()]

    return render(request, "activity_feed.html", {"is_agent": is_agent, "alert_data": data})

def _with_analysis(row):
    """A new dict: the case row plus its analysis (or None) and triage. `row` is not changed."""
    # the id is sent as a query parameter, so it is treated as a value and never as SQL
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("case_id", "STRING", row["case_id"])])
    query_job = bigquery_client.query('''
        select * from `ConfluentData.final_case_analysis_data` WHERE case_id=@case_id LIMIT 1;
        ''', job_config=job_config)
    found = [dict(r) for r in query_job.result()]
    analysis = found[0]["case_analysis"] if found else None
    return annotate_case({**row, "analysis": analysis})


def cases(request):
    is_agent = len(PulseAIAgent.objects.filter(agent_id=request.user.id)) > 0
    query_job = bigquery_client.query('''
        select * from `ConfluentData.citizen_raised_cases`;
    ''')

    rows = [dict(r) for r in query_job.result()]
    case_data = [_with_analysis(row) for row in rows]

    return render(request, "cases.html", {"is_agent": is_agent, "case_data": case_data})

def damageAnalysis(request):
    is_agent = len(PulseAIAgent.objects.filter(agent_id=request.user.id)) > 0
    query_job = bigquery_client.query('''
        select * from `PulseAIData.damage_anlaysis`;
    ''')

    data = [dict(r) for r in query_job.result()]
    return render(request, "damage_analysis.html", {"is_agent": is_agent, "damage_analysis_data": data})
