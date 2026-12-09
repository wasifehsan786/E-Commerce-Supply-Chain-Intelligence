-- Reviews rolled up to one row per order (a few orders have more than one review).
select
    order_id,
    avg(review_score)                          as review_score,
    min(review_score)                          as min_review_score,
    string_agg(comment_message, ' | ')         as comment_message,
    count(comment_message) > 0                 as has_comment
from {{ ref('stg_reviews') }}
group by order_id
