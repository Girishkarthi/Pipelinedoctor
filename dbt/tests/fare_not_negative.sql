select * from {{ source('raw', 'trips') }} where fare < 0
