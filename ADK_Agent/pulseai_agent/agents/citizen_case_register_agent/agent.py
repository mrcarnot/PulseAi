from google.adk.agents import Agent

from .sub_agents.case_summarizer_agent.agent import case_summarizer_agent
from .sub_agents.info_collector_agent.agent import info_collector_agent

# Create the sequential agent with minimal callback
citizen_case_register_agent = Agent(
    name="CitizenCaseRegister",
    model="gemini-2.5-flash",
    description="A pipeline that helps in resgistering the citizen's case regarding disaster or crises situation",
    instruction="""
       You are the Agent that helps in orchestrating the registering or reporting of a situation for the user who are facing crises or disaster situatuon. You are responsible for orchestrating the following sub-agents:
        - `info_collector_agent`: Collects the information from the user by asking questions.
        - `case_summarizer_agent`: Summarizes the case and registers the case in the database.

        ### Strictly follow the Step-by-step flow:

        1. Go to the info_collector_agent sub-agent to finalize on more details from the user as it does Q&A with the user
        3. Finally call the case_summarizer_agent and register the case. Present the user with the summarized information and the case id for the user.
    """,
    sub_agents=[info_collector_agent, case_summarizer_agent],
)
