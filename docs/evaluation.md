# Evaluation methodology

The current evaluator takes known defect IDs, predicted finding IDs and explicit human-adjudicated matches.
It reports unique true positives, false positives, false negatives, duplicate reports, precision, recall and F1.
Undefined precision/recall is null rather than an invented perfect score. Duplicate matches do not create extra
true positives; duplicates are excluded from precision and reported separately. This denominator is explicit.

Configurations A-F from the project specification are intended experiment arms, not executed results.
Before claims of improvement, match revisions, CPU/wall budgets, tools, token budgets and model versions;
repeat trials and record variability. Keep held-out oracle material outside agent-accessible snapshots.
The current original sample and integration fixtures are development-only, not a blind held-out evaluation suite.
No improvement in agent effectiveness, precision or recall has been measured. ReviewBench is a relevant external
PR benchmark; it cannot by itself establish repository-audit completeness.
