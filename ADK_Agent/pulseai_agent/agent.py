import os

from google.adk.agents.llm_agent import Agent

from .agents.citizen_case_register_agent.agent import citizen_case_register_agent
from .agents.rescue_live_detection_agent.agent import rescue_live_detection_agent
from .agents.satellite_damage_detection_agent.agent import satellite_damage_detection_agent

os.environ.get("GOOGLE_GENAI_USE_VERTEXAI")
os.environ.get("GOOGLE_CLOUD_PROJECT")
os.environ.get("GOOGLE_CLOUD_LOCATION")

root_agent = Agent(
    model='gemini-2.5-flash',
    name='pulseai_manager_agent',
    description="Pulse AI Manager agent",
    instruction="""
       You are an orchestrator agent. Your job is to analyze the users query and decide which specialized agent should handle it. 

        1. citizen_case_register_agent: This agent is responsible interacting with the user to register/report their case regarding a crises/disaster situation they are facing.
        2. rescue_live_detection_agent: This agent is responsbile for detecting humans in a image of disaster so that it is easy to provide rescue help.
        3. satellite_damage_detection_agent: This agent is responsible for helping the user with analysis of damage detection to buildings post disaster for a given area.
    """,
    sub_agents=[
        citizen_case_register_agent,
        rescue_live_detection_agent,
        satellite_damage_detection_agent
    ],
    tools=[]
)
