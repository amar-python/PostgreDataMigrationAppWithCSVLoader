# Prompt 01: count SKIP alternates as NOT RUN, not as assertions
Status: NOT EXECUTED. Needs Amar's approval.
Patch already prepared and tested on a snapshot: /home/claude/work/PROPOSED_gate_counter_skip_alternates.patch

Prompt to run once approved:
> In tests/unit/test_tier_s_threshold.py, apply PROPOSED_gate_counter_skip_alternates.patch. Run that test file with
> PATH=/usr/bin:/bin:$PATH. Expect 4 passed and the count to equal min_total_assertions (159). Do not change the threshold.
