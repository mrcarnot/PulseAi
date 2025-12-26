CREATE TABLE `iot-sensors` (
    key STRING,
    reading_value double,
    sensor_id STRING,
    event_location STRING,
    summed_ts TIMESTAMP(3) NOT NULL,
    WATERMARK FOR summed_ts AS summed_ts
)
DISTRIBUTED BY (key)
WITH (
  'value.format' = 'json-registry',
  'key.format' = 'raw'
);


CREATE TABLE `emergency-triggers` (
    key STRING,
    alert_origin STRING,
    alert_info_json STRING,
    summed_ts TIMESTAMP(3) NOT NULL,
    WATERMARK FOR summed_ts AS summed_ts
)
DISTRIBUTED BY (key)
WITH (
  'value.format' = 'json-registry',
  'key.format' = 'raw'
);


INSERT INTO `emergency-triggers`
SELECT key, 'SENSOR_ALERT', JSON_OBJECT(
  'reading_value' VALUE reading_value, 
  'event_location' VALUE event_location
  ), CURRENT_TIMESTAMP
FROM
(SELECT
  key,
  event_location,
  sensor_id,
   reading_value,
    ML_DETECT_ANOMALIES(reading_value, summed_ts, JSON_OBJECT('p' VALUE 1, 'q' VALUE 1, 'd' VALUE 1, 'minTrainingSize' VALUE 10, 'enableStl' VALUE false))
    OVER (
        ORDER BY summed_ts
        RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS anomaly
FROM `iot-sensors`
)
WHERE anomaly.is_anomaly=true;
