from google.adk.agents import SequentialAgent

from .sub_agents.damage_detection_agent.agent import damage_detection_agent
from .sub_agents.damage_summarizer_agent.agent import damage_summarizer_agent

satellite_damage_detection_agent = SequentialAgent(
    name="satellite_damage_detection_agent",
    sub_agents=[damage_detection_agent, damage_summarizer_agent],
    description="A pipeline that detects and displays the level of damages caused to buildings pre and post disaster",
)
