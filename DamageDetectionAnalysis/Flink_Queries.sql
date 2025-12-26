CREATE TABLE satellite_image_pairs (
  `key` STRING,
  location STRING,
  current_image STRING,
  previous_image STRING,
  arrival_time TIMESTAMP(3),
  PRIMARY KEY (`key`) NOT ENFORCED
)
DISTRIBUTED BY (`key`)
WITH (
  'value.format' = 'json-registry',
  'key.format' = 'raw'
);



CREATE VIEW satellite_comparison_jobs AS
SELECT 
    c.location AS `key`,
    c.location,
    c.full_uri AS current_image,
    p.full_uri AS previous_image,
    c.event_ts AS arrival_time
FROM (
    SELECT 
        location,
        full_uri,
        event_ts,
        ROW_NUMBER() OVER (
          PARTITION BY location
          ORDER BY event_ts DESC
        ) AS row_num
    FROM (
        SELECT 
            REGEXP_EXTRACT(
              CAST(AttributesMap['objectId'] AS STRING),
              '([^/]+)/[^/]+$',
              1
            ) AS location,
            'gs://' || CAST(AttributesMap['bucketId'] AS STRING)
              || '/' || CAST(AttributesMap['objectId'] AS STRING) AS full_uri,
            TO_TIMESTAMP(
              REPLACE(
                REPLACE(CAST(AttributesMap['eventTime'] AS STRING), 'T', ' '),
                'Z',
                ''
              ),
              'yyyy-MM-dd HH:mm:ss.SSSSSS'
            ) AS event_ts
        FROM `satellite-file-events`
    )
) c
JOIN (
    SELECT 
        location,
        full_uri,
        event_ts,
        ROW_NUMBER() OVER (
          PARTITION BY location
          ORDER BY event_ts DESC
        ) AS row_num
    FROM (
        SELECT 
            REGEXP_EXTRACT(
              CAST(AttributesMap['objectId'] AS STRING),
              '([^/]+)/[^/]+$',
              1
            ) AS location,
            'gs://' || CAST(AttributesMap['bucketId'] AS STRING)
              || '/' || CAST(AttributesMap['objectId'] AS STRING) AS full_uri,
            TO_TIMESTAMP(
              REPLACE(
                REPLACE(CAST(AttributesMap['eventTime'] AS STRING), 'T', ' '),
                'Z',
                ''
              ),
              'yyyy-MM-dd HH:mm:ss.SSSSSS'
            ) AS event_ts
        FROM `satellite-file-events`
    )
) p
ON c.location = p.location
AND c.row_num = 1
AND p.row_num = 2;



INSERT INTO satellite_image_pairs
SELECT
  `key`,
  location,
  current_image,
  previous_image,
  arrival_time
FROM satellite_comparison_jobs;
