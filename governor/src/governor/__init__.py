"""SelfLearning governor: the independent checker VM (docs/PLAN.md, section 10).

It holds the signing key, the examiner and every grader, the exam items, the gates, the
alarms and the approval page. The brain can propose changes; only the governor can test,
sign and promote them. The code arrives in milestone M4; this package exists in M0 so the
uv workspace resolves.
"""
