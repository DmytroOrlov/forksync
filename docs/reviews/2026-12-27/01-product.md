# Independent product review · first pass

Work in Russian. This is a design exercise before an audit. Produce a short, stand-alone decision memo that we will compare with a real system later. No implementation or execution is authorized.

For this reply use only this message and general engineering knowledge. Do not look anything up, open files, inspect a workspace, use prior chats or ask another agent to investigate. The reference material is deliberately withheld. If you have already been shown the implementation, an incident report or a proposed solution for this particular product, say what you saw and stop. A fresh context is required for this pass.

## The job

I maintain a personal fork of a rapidly changing software project. I want a particular upstream revision, usually every week. My changes are valuable but do not necessarily belong upstream. Some will become redundant as the upstream project evolves. I have a prepared Git repository, the project's normal ways of building and testing it, and access to a coding assistant. The model or provider I can use may change next week.

I want to choose the target, understand what I am authorizing and get back to my own work on the same laptop. Roughly half a day is a useful operating target. Include preparation, all unsuccessful attempts, my attention, machine time, model use, later repairs and what happens next week in your cost comparison. I do not want to routinely relay instructions, results or repair requests between sessions. My ambition is for at least 99% of ordinary approved updates to finish without further human coordination or repair. This is a goal to test. A consequential decision outside my authorization should come back to me with the work preserved and the decision made clear.

The result I want is a locally usable, independently checked update at the chosen target. Keep the behaviors I care about and legitimate upstream improvements. Preserve a reviewable series of my changes with their authors, messages and responsibilities when I request it. Protect my original work, respect the approved budget and make uncertainty visible. Do not publish or install anything. A useful partial result is worth saving and still counts as unfinished.

## Think before choosing a design

Invent two or three concrete small examples yourself. Walk each all the way from the user's request to what the user actually has at the end and at the next update. Include an ordinary success and a case that could look successful while doing real harm. In at least one example vary just one assumption, such as what the available assistant can do, while keeping the desired result fixed. Say which observation distinguishes success from a convincing failure. Use concrete changes and describe the observed outcome you would expect.

Propose the system you would choose today with no installed design to defend. Explain how it works through your examples, who or what can make each consequential decision, what can be recovered, and which work the human still does. Compare it with the most credible simpler way to get the same outcome, including using existing tools directly. Give the strongest argument against your own choice.

Record the few properties you would pay to guarantee, the trade-offs you would accept and the observations that would change your mind. Separate user requirements from your assumptions. State a prediction about the most expensive failure and a way to disprove it. Keep enough detail that a later reader can tell whether your design actually changed.

End this reply with **«Исходный проект зафиксирован. Готов к материалам ревью.»** Then wait. This first memo stays as written, even if later evidence changes every conclusion.
