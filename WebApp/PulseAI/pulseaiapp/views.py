from django.shortcuts import render
from django.contrib.auth import authenticate
from django.http import HttpResponseRedirect, JsonResponse
from django.urls import reverse
from django.contrib import auth
from django.contrib import messages
from .models import *
from google.cloud import bigquery
from django.contrib.auth.models import User
import json


bigquery_client = bigquery.Client()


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
    query_job1 = bigquery_client.query(f'''
        select * from `ConfluentData.emergency_triggers` order by summed_ts desc;
    ''')

    data = query_job1.result()
    data = [dict(r) for r in data]

    for row in data:
        alert_info_json = json.loads(row['alert_info_json'], strict=False)
        if row["alert_origin"] == "TWEET_INC_ALERT":
            row["alert_info_json"] = f"AI Provided analysis: \n {alert_info_json['ai_analysis']} \n\n Origin Tweet: {alert_info_json['original_tweet']} \n"
        else:
            row["alert_info_json"] = f"Sensor Location: {alert_info_json['event_location']} \n\n Distaster Index Reading: {alert_info_json['reading_value']} \n"

    return render(request, "activity_feed.html", {"is_agent": is_agent, "alert_data": data})

def cases(request):
    is_agent = len(PulseAIAgent.objects.filter(agent_id=request.user.id)) > 0
    query_job = bigquery_client.query(f'''
        select * from `ConfluentData.citizen_raised_cases`;
    ''')

    data1 = query_job.result()
    data1 = [dict(r) for r in data1]

    for row in data1:
        query_job = bigquery_client.query(f'''
        select * from `ConfluentData.final_case_analysis_data` WHERE case_id="{row['case_id']}" LIMIT 1;
        ''')

        data2 = query_job.result()
        data2 = [dict(r) for r in data2]
        if len(data2) !=0:
            data2 = dict(data2[0])
            row["analysis"] = data2["case_analysis"]
        else:
            row["analysis"] = None

    return render(request, "cases.html", {"is_agent": is_agent, "case_data":data1})

def damageAnalysis(request):
    is_agent = len(PulseAIAgent.objects.filter(agent_id=request.user.id)) > 0
    query_job = bigquery_client.query(f'''
        select * from `PulseAIData.damage_anlaysis`;
    ''')

    data = query_job.result()
    data = [dict(r) for r in data]
    return render(request, "damage_analysis.html", {"is_agent": is_agent, "damage_analysis_data": data})