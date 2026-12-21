# Question-first lessons: acceptance criteria

The knowledge graph models coverage and relationships, not mastery. A topic can be mapped without an authored lesson; the UI must distinguish those states. This pilot has self-contained lessons for the first two bank transfer steps (7 of 118 topics). The historical content audit remains a snapshot of the graph before this change.

## Authoring and review

For each canonical topic, choose non-overlapping questions with answers that together cover:

- **Foundation:** define the concept, its units and boundaries; compare with concepts it is confused with.
- **Purpose and use:** what capability it enables, where it appears, why an engineer would choose it.
- **Mechanism:** follow a concrete input through the representation or operation to a visible result.
- **Engineering:** typical failures, when each choice fits, trade-offs, explicit contracts and boundaries.
- **Transfer:** solve unfamiliar examples without looking at the answer; questions must test application, not repeat the definition.

The first answer should make sense on the page itself. Use a short paragraph or small example; link to another canonical question for a prerequisite rather than repeating its explanation. Link primary sources to the relevant section and specify what to read. No pretend APIs, undefined examples, or generic external courses presented as the lesson. A local simulator is explicitly labelled as such.

## Data and navigation

`src/data/topic-lessons.json` is keyed by canonical graph topic ID. Each group contains stable question IDs, answers and optional example/related links. Checks reveal solutions separately; targeted external readings include a fragment and a reading task. The graph remains the source of topic/project relationships. Question links use `#catalog/<topic>/<question>`; all questions are indexed in global search. Dictionary aliases link to the canonical answers. The same lesson is used by all products rather than copied into product-specific content.

Pilot acceptance: a learner can understand the first three topics without external reading, explain representation and errors, choose numerical types, and verify the amount contract with valid and invalid inputs. The second step extends this to the CPU, memory, process and durable storage foundations. Compare two simulated scenarios: API A restarting before and after acknowledged database commit, with API B looking up the shared record. The experiment is an in-memory teaching model, not a real server, database, payment or durability test. Actual transaction atomicity and retry safety remain separate steps. Each route step has an explicit target outcome and explains why each prerequisite matters. Structural tests and arithmetic checks do not establish learning quality; repeat the user's walkthrough before scaling to the remaining topics.
