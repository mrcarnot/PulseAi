CREATE TABLE `citizen_raised_cases` (
    key STRING,
    case_id STRING,
    case_image_uri STRING,
    case_summary STRING,
    summed_ts TIMESTAMP(3) NOT NULL,
    WATERMARK FOR summed_ts AS summed_ts
)
DISTRIBUTED BY (key)
WITH (
  'value.format' = 'json-registry',
  'key.format' = 'raw'
);



CREATE TABLE final_case_analysis (
  `key` STRING,
  case_id STRING,
  case_summary STRING,
  case_analysis STRING,
  summed_ts TIMESTAMP(3) NOT NULL,
  WATERMARK FOR summed_ts AS summed_ts,
  PRIMARY KEY (`key`) NOT ENFORCED
)
DISTRIBUTED BY (`key`)
WITH (
  'value.format' = 'json-registry',
  'key.format' = 'raw'
);
