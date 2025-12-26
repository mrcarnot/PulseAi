CREATE CONNECTION googleai_connection
WITH (
  'type' = 'googleai',
  'endpoint' = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent',
  'api-key' = '<API_KEY>'
);


CREATE MODEL disaster_classifier
INPUT (`text` VARCHAR)
OUTPUT (`output` VARCHAR)
WITH (
  'googleai.connection' = 'googleai_connection',
  'googleai.system_prompt' = 'You are an emergency response AI. Analyze the tweet. If it describes a real-time disaster (fire, flood, earthquake), reply with the word "VERIFIED" followed by a 10-word summary. If it is noise or not an emergency, reply with "IGNORE".',
  'provider' = 'googleai',
  'task' = 'text_generation'
);

INSERT INTO `verified-incidents`
SELECT 
  key,
  `output` AS ai_analysis,
  tweet_content AS original_tweet
FROM `raw-tweets`,
LATERAL TABLE(
  ML_PREDICT('disaster_classifier', tweet_content)
);

INSERT INTO `emergency-triggers`
SELECT key, 'TWEET_INC_ALERT', JSON_OBJECT(
  'ai_analysis' VALUE ai_analysis, 
  'tweet_content' VALUE tweet_content
  ), CURRENT_TIMESTAMP

FROM `verified-incidents`
WHERE ai_analysis LIKE 'VERIFIED%';