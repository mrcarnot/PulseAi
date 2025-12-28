from google.adk.agents import LlmAgent
from .tools import submit_cloud_run_job


damage_detection_agent = LlmAgent(
    name="damage_detection_agent",
    model="gemini-2.5-flash",
    description="Helps in annotating images with damage information post the disaster",
    instruction="""
        You are an agent that helps in identifying the damages caused to the buildings post the disaster.

        Your main job is to run a cloud run job using the tool `submit_cloud_run_job` which annotates the post disaster image with amount of damage caused to each of the buildings.

        To call the tool use the data from the below:
        {satellite_image_data}
    """,
    tools=[submit_cloud_run_job],
    output_key="damage_detected_info"
)