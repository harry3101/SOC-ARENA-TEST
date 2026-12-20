-- Allow negative points_awarded / totals after the two free attempts.
alter table public.submissions
  drop constraint if exists submissions_points_awarded_check;

alter table public.completed_questions
  drop constraint if exists completed_questions_points_awarded_check;

alter table public.scores
  drop constraint if exists scores_total_points_check;
