# LifeOS Database Schema

## Phase 1 Tables (`0001_initial_users`)
- `users`, `user_preferences`

## Phase 2 Tables (`0002_core_life_management`)
- `life_areas`, `life_area_notes`, `goals`, `projects`, `milestones`, `tasks`, `task_dependencies`, `calendar_events`, `habits`, `habit_logs`

## Phase 3 Tables (`0003_adaptive_engine`)
- `adaptation_events`, `schedule_proposals`, `schedule_changes`

## Phase 4 Tables (`0004_ai_copilot`)
- `conversations`, `messages`, `copilot_action_proposals`

## Phase 5 Tables (`0005_memory_and_insights`)
- `structured_memories`: User-inspectable, toggleable, and deletable memory entries (`preference`, `decision`, `goal_context`, `feedback`, `ongoing_context`) sourced manually or from Adaptive Engine rejection feedback.
