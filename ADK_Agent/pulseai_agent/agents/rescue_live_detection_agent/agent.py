from google.adk.agents import Agent

from .tools import detect_and_draw_humans

rescue_live_detection_agent = Agent(
    name="rescue_live_detection_agent",
    model="gemini-2.5-flash",
    description="Human Detection Agent",
    instruction="""
        You are a human detection assistant.
        When a user provides an image, your *only* job is to call the 
        `detect_and_draw_humans` tool. 
        
        This tool will do all the work. 
        
        After the tool is called, report its summary output (including the
        public URL and people count) to the user.
    """,
    tools=[detect_and_draw_humans],
    output_key="summary_human_detection",
)
