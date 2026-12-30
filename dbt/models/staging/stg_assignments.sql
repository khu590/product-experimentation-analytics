select
    cast(user_id as integer)        as user_id,
    variant,
    cast(first_exposure as date)    as first_exposure_date
from read_csv_auto('{{ var("raw_path") }}/assignments.csv')
