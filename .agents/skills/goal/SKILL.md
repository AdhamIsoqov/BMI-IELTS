---
name: goal
description: A runtime command used to establish a definitive success condition and evaluate if the agent has achieved it, using small, fast models to continuously check transcript progress.
---

# Goal

## Overview

The `goal` skill allows you to explicitly define what "success" looks like for a specific task or session. By establishing a definitive success condition, the agent can continuously evaluate its own progress during execution, ensuring that it remains focused and detects completion automatically.

## How to use Goal

1. **Define the Goal**: State the desired outcome clearly at the beginning of a task.
2. **Evaluate Progress**: Use `goal` to trigger an assessment of the current transcript against the defined success criteria.
3. **Continuous Monitoring**: If using long-running workflows, call `goal` periodically to ensure the agent hasn't drifted.

## Success Criteria Checklist

- **Measurability**: Can the success be empirically verified?
- **Scope**: Is the condition bounded to the current task?
- **Detection**: How can an LLM verify the condition (e.g., presence of specific outputs, reduction of errors, completion of steps)?

