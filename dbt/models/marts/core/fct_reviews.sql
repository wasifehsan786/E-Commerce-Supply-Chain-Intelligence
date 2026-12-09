select *, review_score >= 4 as is_positive, review_score <= 2 as is_negative
from {{ ref('stg_reviews') }}
