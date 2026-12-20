from google.adk.agents import LlmAgent

from .tools import fetch_inference_data, save_data_bigquery

damage_summarizer_agent = LlmAgent(
    name="damage_summarizer_agent",
    model="gemini-2.5-flash",
    description="Summarizes the damage detected information",
    instruction="""
        You are a expert agent in summarizing the details regarding damages caused to buildings post the disaster.

        You have following data about the damage detected:
        {damage_detected_info}

        To get the information about the inference data call the tool `fetch_inference_data` and pass the inference url.

        Once you have the data summarize the details in a proper format including the link for overlay image but not for inference data instead use the inference data information have got.

        One more thing that you should inform the user is that below are colour codes depecting the level of damage in the overlay image:

        "no-damage": Green,
        "minor-damage": Blue,
        "major-damage": Orange,
        "destroyed": Red,
        "un-classified": White

        Finally call the tool save_data_bigquery passing the summary, overlay image url, pre image url and post image url.

    """,
    output_key="damage_detection_summary",
    tools=[fetch_inference_data, save_data_bigquery]
)
