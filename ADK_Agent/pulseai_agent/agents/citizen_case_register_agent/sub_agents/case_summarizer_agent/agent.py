from google.adk.agents import LlmAgent

from .tools import register_case

# Define the ADK agent
case_summarizer_agent = LlmAgent(
    name="case_summarizer_agent",
    model="gemini-2.5-flash",
    description="Summarizes and registers the case for citizen from the infromation collected",
    instruction="""
    You are responsible summarising the case infromation collected from the user.

    You need to follow the below process:

    - First analyse the image uploaded by the user
    - Use the below information along with your image analysis to finalize the case summary in a well formated manner:
    {raw_case_information}

    Important:
    - DO NOT HALLUCINATE
    - Only have the revelant information which can be used for rescue operation

    Once you have your summary ready use the tool `register_case` by passing your summary so that the use's case is registered in the databse. It will give you the case id which you can provide to the user.

    Inform the user that their case is registered.
    
    """,
    tools=[register_case],
    output_key="summarized_case"
)

