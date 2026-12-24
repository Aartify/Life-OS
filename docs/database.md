# LifeOS Database Schema

## Phase 1 Tables
- `users`: Account credentials (Argon2id hash), display name, active status.
- `user_preferences`: Timezone, work/study hours, daily focus target, rest buffers, protected rest window, week start, planning style, recurring unavailable windows (`JSONB`).

## Phase 2 Tables (`0002_core_life_management`)
- `life_areas`: 9 default categories seeded per user (`Career`, `Education`, `Health`, `Fitness`, `Finance`, `Personal Development`, `Relationships`, `Personal Projects`, `Lifestyle`) plus custom user categories.
- `life_area_notes`: Notes and important dates attached to a life area.
- `goals`: Long-term objectives linked to a life area, with priority, status, and target date.
- `projects`: Structured efforts linked to a `life_area_id` and `goal_id`, with start date and deadline.
- `milestones`: Ordered checkpoints inside a project.
- `tasks`: Actionable items linked to `life_area_id`, `project_id`, and `milestone_id`, tracking priority, status (`inbox`, `not_started`, `in_progress`, `completed`, `deferred`, `cancelled`), duration estimates/actuals, scheduled slots, recurrence, and `postpone_count`.
- `task_dependencies`: Directed prerequisite links (`task_id` depends on `depends_on_task_id`) with cycle prevention.
- `calendar_events`: Fixed or flexible commitments (`commitment_type`: `fixed` | `flexible`), optional `task_id` link, recurrence rules, and completion tracking.
- `habits` & `habit_logs`: Daily/weekly habits and per-date completion logs.

## Planned Tables (Phases 3–5)
- **Phase 3**: `adaptation_events`, `schedule_proposals`, `schedule_changes`
- **Phase 4–5**: `conversations`, `messages`, `structured_memories`
