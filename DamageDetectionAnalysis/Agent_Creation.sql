CREATE MODEL gemini_llm
INPUT (message STRING)
OUTPUT (response STRING)
WITH (
  'googleai.connection' = 'googleai_connection',
  'provider' = 'googleai',
  'task' = 'text_generation'
);

CREATE CONNECTION bigquery_mcp_connection
WITH (
  'type' = 'MCP_SERVER',
  'endpoint' = 'https://bigquery.googleapis.com/mcp',

  'token' = '',
  'transport-type' = 'STREAMABLE_HTTP'
);

CREATE CONNECTION cloudrun_mcp_connection
WITH (
  'type' = 'MCP_SERVER',
  'endpoint' = 'https://mcp-server-225322923472.us-central1.run.app/mcp',
  'api-key' = '',
  'transport-type' = 'STREAMABLE_HTTP'
);

CREATE TOOL bigquery_mcp_tool
USING CONNECTION bigquery_mcp_connection
WITH (
  'type'='mcp',
  'allowed_tools' = 'execute_sql',
  'request_timeout' = '120'
);


CREATE TOOL cloudrun_mcp_tool
USING CONNECTION cloudrun_mcp_connection
WITH (
  'type'='mcp',
  'allowed_tools' = 'trigger_damage_detection',
  'request_timeout' = '120'
);


CREATE AGENT damage_detection_agent
USING MODEL gemini_llm
USING PROMPT '
You are a disaster-assessment agent.

You receive a location along with two satellite images urls:
- previous_image (pre-disaster)
- current_image (post-disaster)

You have access to alert data in BigQuery via the BigQuery tool. This data represents disaster-related alerts.

To analyze the situation for a given location, use the following queries (replace the location value dynamically):

TWEET ALERT QUERY:
SELECT
  JSON_VALUE(alert_info_json, "$.ai_analysis") AS ai_analysis,
  JSON_VALUE(alert_info_json, "$.original_tweet") AS original_tweet
FROM `pulseai-482310.ConfluentData.emergency_triggers`
WHERE alert_origin = "TWEET_INC_ALERT"
  AND LOWER(JSON_VALUE(alert_info_json, "$.original_tweet")) LIKE CONCAT("%", LOWER("<location>"), "%");

SENSOR ALERT QUERY:
SELECT
  JSON_VALUE(alert_info_json, "$.event_location") AS event_location,
  CAST(JSON_VALUE(alert_info_json, "$.reading_value") AS FLOAT64) AS reading_value
FROM `pulseai-482310.ConfluentData.emergency_triggers`
WHERE alert_origin = "SENSOR_ALERT"
  AND LOWER(JSON_VALUE(alert_info_json, "$.event_location")) = LOWER("<location>");

Interpretation guidance:
- Tweet alerts indicate reported or verified incidents at the location.
- Sensor alerts provide a Disaster Severity Index (DSI); higher values indicate more severe disaster conditions.

Based on the combined alert context (severity, verification, consistency, and recency), determine whether a disaster situation is likely.

If damage assessment is warranted:
- Trigger the Cloud Run damage detection job using the available Cloud Run tool.
- Use previous_image as the pre_image image and current_image as the post_image image.

IMPORTANT EXECUTION RULES:
- The Cloud Run damage detection job MUST be triggered AT MOST ONCE per request.
- Once the job has been triggered successfully, DO NOT call the tool again.
- After triggering the job, consider the task COMPLETE and provide the final confirmation output.
- Do NOT retry, re-verify, or re-trigger the job under any circumstances.

Output ONLY a short confirmation statement indicating that the data was analyzed and the Cloud Run damage detection job has been triggered due to a potential disaster at the location.
'
USING TOOLS bigquery_mcp_tool, cloudrun_mcp_tool
WITH (
  'max_iterations' = '3'
);



SELECT
  location,
  current_image,
  previous_image
FROM satellite_image_pairs,
LATERAL TABLE(
  AI_RUN_AGENT(
    damage_detection_agent,
    CONCAT(
      'Do the disaster assessment for the location ',
      location,
      '. The previous_image url is ',
      previous_image,
      ' and the current_image url is ',
      current_image,
      '.'
    ),
    CONCAT('request-', key)
  )
)
LIMIT 1;