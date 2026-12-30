-- Singular test: a user cannot have more leads than sessions.
select user_id from {{ ref('fct_experiment_users') }}
where leads > sessions
