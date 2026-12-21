# pstack model configuration. One line per role. Delete a line to fall back to the skill default.
# inherit-parent means to use the current chat model and reasoning effort.
# Omit the model and effort arguments for inherited roles. Each panel entry is one participant.
# defaults: 3
# budget: large (xhigh)
feature, refactoring: inherit-parent
bug-fix: inherit-parent
perf-issue: inherit-parent
hillclimb: inherit-parent
judgment and prose: inherit-parent
arena runners: inherit-parent, inherit-parent, inherit-parent
arena cross-judge pool: inherit-parent, inherit-parent
swarm workers: inherit-parent
interrogate reviewers: inherit-parent, inherit-parent, inherit-parent
