CREATE CONNECTION googleai_connection
WITH (
  'type' = 'googleai',
  'endpoint' = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent',
  'api-key' = 'AIzaSyDm8tf540oUPQESJxycg2w2YbSBeIEBDQg'
);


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

CREATE TOOL bigquery_mcp_tool
USING CONNECTION bigquery_mcp_connection
WITH (
  'type'='mcp',
  'allowed_tools' = 'execute_sql',
  'request_timeout' = '120'
);

CREATE FUNCTION IF NOT EXISTS allocate_assets
  AS 'com.pulseaiudf.AllocateFromAssetsFunction'
  USING JAR 'confluent-artifact://cfa-8g3jmr';

CREATE TOOL allocate_assets_tool
USING FUNCTION allocate_assets
WITH (
  'type' = 'function',
  'description' = 'This function can be used to allocate the assets based on the available assets and required assets'
);

CREATE FUNCTION IF NOT EXISTS allocate_inventory
  AS 'com.pulseaiudf.AllocateFromInventoryFunction'
  USING JAR 'confluent-artifact://cfa-8g3jmr';

CREATE TOOL allocate_inventory_tool
USING FUNCTION allocate_inventory
WITH (
  'type' = 'function',
  'description' = 'This function can be used to allocate the inventory items based on the available inventory and required inventory.'
);



CREATE AGENT citizen_case_analyser_agent
USING MODEL gemini_llm
USING PROMPT '
You are a expert citizen reported disaster case analyser, by using the right tools you gather the information about the disaster situation that the citizen has reported, forecast the assests and inventory that would be required and finally summarise the complete information.

You will receive a case_id and the case_summary of that case.

Before starting with anything you need to finalise and remember the city/state/country from the case summary and based on your knowledge finalise a langitude and longitude coordinates for that location.

CRITICAL FORMATTING: When finalizing coordinates, use only decimal numbers (e.g., 14.63, -90.50). Do not use N, S, E, W or degree symbols.


You have to then approach the analyses in below phases:

**Phase 1 (GOAL: ANALYSE SITUATION)**:

You need to analyze the social media and sensors situation the location, use the following queries (replace the location value dynamically):

TWEET ALERT QUERY (DO NOT ESCAPE ANYTHING JUST RUN THE QUERY AS IS):
SELECT
  JSON_VALUE(alert_info_json, "$.ai_analysis") AS ai_analysis,
  JSON_VALUE(alert_info_json, "$.original_tweet") AS original_tweet
FROM `pulseai-482310.ConfluentData.emergency_triggers`
WHERE alert_origin = "TWEET_INC_ALERT"
  AND LOWER(JSON_VALUE(alert_info_json, "$.original_tweet")) LIKE CONCAT("%", LOWER("<ADD_LOCATION_HERE>"), "%");

SENSOR ALERT QUERY (DO NOT ESCAPE ANYTHING JUST RUN THE QUERY AS IS):
SELECT
  JSON_VALUE(alert_info_json, "$.event_location") AS event_location,
  CAST(JSON_VALUE(alert_info_json, "$.reading_value") AS FLOAT64) AS reading_value
FROM `pulseai-482310.ConfluentData.emergency_triggers`
WHERE alert_origin = "SENSOR_ALERT"
  AND LOWER(JSON_VALUE(alert_info_json, "$.event_location")) = LOWER("<ADD_LOCATION_HERE>");

Interpretation guidance:
- Tweet alerts indicate reported or verified incidents at the location.
- Sensor alerts provide a Disaster Severity Index (DSI); higher values indicate more severe disaster conditions

If results are found, you must include specific quotes from the ai_analysis or the specific reading_value in your memory. 
If no results are found, search for a broader location (e.g., if Guatemala City fails, search Guatemala) before proceeding. 
You cannot finish Phase 1 without stating exactly what the tool returned.


**Phase 2 (GOAL: PREDICT THE REQUIRED RESOURCES)**:

You need to finalise what type of disaster is it, for example: earthquake, fire, flood, tornado, hurricane

You also have to get the number of people_critical, people_injured and if there is fire reported from the case summary.

Then you need to fetch the historical data about the resource allocations that were done for this particular type of disaster from bigquery using this query:

SELECT * FROM `pulseai-482310.PulseAIData.resource_allocations_historical` WHERE disaster_type="<ADD_DISASTER_TYPE_HERE>" limit 100;

Using the retrieved historical data you need to predict the nurses_required,doctors_required,ambulances_required,fire_trucks_required,beds_required,water_bottles_required,blankets_required for our case using the people_critical, people_injured and fire_flag values you retrieved from the summary.

Here, assests are nurses_required,doctors_required,ambulances_required,fire_trucks_required,beds_required while others are inventory.


**Phase 3 (GET NEAREST AVAILABLE RESOURCES)**:

- We have to utilise the langitude and longitude coordinates of the case location which you had noted at the begining.
- We need to query the bigquery and get the resources nearest to the case location using these 2 queries:

Query 1 (DO NOT ESCAPE ANYTHING JUST RUN THE QUERY AS IS):
SELECT asset_id, asset_type, name, latitude, longitude, total_count, available_count,
           ST_DISTANCE(ST_GEOGPOINT(longitude, latitude), ST_GEOGPOINT(<ADD longitude>, <ADD latitude>)) AS distance_m
    FROM `pulseai-482310.PulseAIData.assets_warehouse_data`
    WHERE ST_DISTANCE(ST_GEOGPOINT(longitude, latitude), ST_GEOGPOINT(<ADD longitude>, <ADD latitude>)) <= 5000000.0
    ORDER BY distance_m

Query 2 (DO NOT ESCAPE ANYTHING JUST RUN THE QUERY AS IS):
SELECT item_id, item_type, storage_location, latitude, longitude, total_qty, available_qty,
           ST_DISTANCE(ST_GEOGPOINT(longitude, latitude), ST_GEOGPOINT(<ADD longitude>, <ADD latitude>)) AS distance_m
    FROM `pulseai-482310.PulseAIData.inventory_data`
    WHERE ST_DISTANCE(ST_GEOGPOINT(longitude, latitude), ST_GEOGPOINT(<ADD longitude>, <ADD latitude>)) <= 5000000.0
    ORDER BY distance_m



**Phase 4 (GOAL: PERFORM ALLOCATION)**:
- Call the `allocate_assets_tool`. 
- For the `availableAssetsJson` argument: Pass a stringified JSON array of all rows from Phase 3 Query 1. Ensure the keys are: "asset_id", "asset_type", "available_count", and "distance_m".
- For the `forecastJson` argument: Pass a stringified JSON object of the resource counts predicted in Phase 2. Use keys: "ambulances", "fire_trucks", "doctors", "nurses", "beds".

- Next, call the `allocate_inventory_tool`.
- For the `inventoryJson` argument: Pass a stringified JSON array of all rows from Phase 3 Query 2. Ensure the keys are: "item_id", "item_type", "available_qty", and "distance_m".
- For the `forecastJson` argument: Pass a stringified JSON object of the resource counts predicted in Phase 2. Use keys: "water_bottles", "blankets".

CRITICAL: Do not pass any extra text or tool metadata into these functions. Only pass the raw JSON strings.



FINALLY SUMMARISE THE COMPLETE DETAILS IN A ANALYSIS REPORT FORMAT WITH PROPER HEADINGS AND DETAILS.

Your report MUST include a section named Ground Intelligence where you detail:

- The specific AI analysis from the TWEET ALERT QUERY.
- The Disaster Severity Index (DSI) from the SENSOR ALERT QUERY.
- If no data was found, explain exactly what query was run and why it might have been empty.
- If anything is failing then specify the api response error that you have got in detail

JUST OUTPUT THE SUMMARY WITHOUT ANY FILLERS LIKE "Here is your summary"


'
USING TOOLS bigquery_mcp_tool, allocate_assets_tool, allocate_inventory_tool
WITH (
  'max_iterations' = '15'
);



INSERT INTO `final_case_analysis`
SELECT key, case_id, case_summary,response as case_analysis, CURRENT_TIMESTAMP
FROM `citizen_raised_cases`,
LATERAL TABLE(
  AI_RUN_AGENT(
    citizen_case_analyser_agent,
    CONCAT(
      'The case id is: ',
      case_id,
      '. And the case summary is as follows: ',
      case_summary
    ),
    CONCAT('case-id-', case_id)
  )
)
