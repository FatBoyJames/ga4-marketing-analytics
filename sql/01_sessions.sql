WITH events AS (
  SELECT
    PARSE_DATE('%Y%m%d', event_date) AS date,
    user_pseudo_id,
    (SELECT value.int_value
     FROM UNNEST(event_params)
     WHERE key = 'ga_session_id') AS ga_session_id,
    event_name,
    event_timestamp,
    traffic_source.source AS source,
    traffic_source.medium AS medium,
    device.category AS device,
    geo.country AS country,
    ecommerce.transaction_id AS transaction_id,
    ecommerce.purchase_revenue_in_usd AS revenue
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
)
SELECT
  CONCAT(user_pseudo_id, '-', CAST(ga_session_id AS STRING)) AS session_id,
  user_pseudo_id,
  MIN(date) AS date,
  MIN(event_timestamp) AS session_start_ts,
  ANY_VALUE(source) AS source,
  ANY_VALUE(medium) AS medium,
  ANY_VALUE(device) AS device,
  ANY_VALUE(country) AS country,
  MAX(IF(event_name = 'view_item', 1, 0)) AS view_item,
  MAX(IF(event_name = 'add_to_cart', 1, 0)) AS add_to_cart,
  MAX(IF(event_name = 'begin_checkout', 1, 0)) AS begin_checkout,
  MAX(IF(event_name = 'purchase', 1, 0)) AS purchase,
  COUNT(DISTINCT IF(event_name = 'purchase', transaction_id, NULL)) AS orders,
  IFNULL(SUM(IF(event_name = 'purchase', revenue, 0)), 0) AS revenue
FROM events
WHERE ga_session_id IS NOT NULL
GROUP BY session_id, user_pseudo_id;